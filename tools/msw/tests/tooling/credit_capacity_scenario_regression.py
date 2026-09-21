"""Pure arithmetic/model tests; synthetic counters are not real play throughput."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from credit_capacity_scenario import scenario, parse_comparisons
import credit_capacity_scenario as capacity
from credit_completion_probe import changed_sources, parse_catalog_summary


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

    def test_safety_headroom_is_separate_from_hard_quota_and_never_launch_pass(self):
        sample = self.sample()
        sample['totals']['Set'] = 1
        result = scenario(sample, users=25, active_users=25, cycles_per_hour=600,
                          safety_fraction=0.7)
        row = result['groups']['Set']
        self.assertEqual(row['assumedConsumptionPerMinute'], 250)
        self.assertEqual(row['safetyBudgetPerMinute'], 245)
        self.assertTrue(row['continuousLowerBoundFits'])
        self.assertFalse(row['withinSafetyEnvelope'])
        self.assertEqual(result['safetyStatus'], 'LOWER_BOUND_EXCEEDS_SAFETY_ENVELOPE')
        self.assertFalse(result['operationalPassClaimed'])

    def test_fixed_overheads_and_recovery_burst_do_not_get_multiplied_by_players(self):
        result = scenario(self.sample(), users=25, active_users=2, cycles_per_hour=60,
                          safety_fraction=0.75, extra_per_minute={'Set': 40},
                          burst_credits={'Set': 650})
        row = result['groups']['Set']
        self.assertEqual(row['workloadConsumptionPerMinute'], 4)
        self.assertEqual(row['assumedConsumptionPerMinute'], 44)
        self.assertEqual(row['headroomPerMinute'], 306)
        self.assertEqual(row['assumedBurstCredits'], 650)
        self.assertEqual(row['creditsAfterAssumedBurst'], 50)
        self.assertFalse(row['burstPreservesReservedHeadroom'])
        self.assertFalse(result['operationalPassClaimed'])

    def test_cleanup_cannot_spend_delete_budget_already_used_by_other_work(self):
        result = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=180,
                          extra_per_minute={'Delete': 50})
        self.assertEqual(result['cleanup']['availableDeleteBudgetAfterOtherWork'], 50)
        self.assertEqual(result['cleanup']['minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget'], 25)

    def test_known_cleanup_deficit_prevents_top_level_fit_despite_small_observed_deletes(self):
        sample = self.sample()
        sample['checkpointKeysCreated'] = 5
        sample['checkpointKeysDeleted'] = 1
        result = scenario(sample, users=25, active_users=25, cycles_per_hour=60)
        self.assertTrue(all(row['withinSafetyEnvelope'] for row in result['groups'].values()))
        self.assertEqual(result['cleanup']['minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget'], 25)
        self.assertEqual(result['modelStatus'], 'LOWER_BOUND_EXCEEDS_BUDGET')
        self.assertEqual(result['safetyStatus'], 'LOWER_BOUND_EXCEEDS_SAFETY_ENVELOPE')
        sample['checkpointKeysCreated'] = 4
        result = scenario(sample, users=25, active_users=25, cycles_per_hour=60)
        self.assertEqual(result['modelStatus'], 'LOWER_BOUND_FITS_FULL_TRACE_REQUIRED')
        self.assertEqual(result['cleanup']['minimumCleanupBacklogGrowthPerMinuteAtSafetyDeleteBudget'], 25)
        self.assertEqual(result['safetyStatus'], 'LOWER_BOUND_EXCEEDS_SAFETY_ENVELOPE')

    def test_sorted_and_list_costs_are_independent_and_unsupplied_groups_are_unknown(self):
        sample = self.sample()
        sample['totals']['ListSorted'] = 3
        result = scenario(sample, users=25, active_users=25, cycles_per_hour=120)
        self.assertEqual(result['groups']['ListSorted']['worldwideCreditsPerMinute'], 100)
        self.assertEqual(result['groups']['ListSorted']['assumedConsumptionPerMinute'], 150)
        self.assertIn('List', result['unmeasuredGroups'])
        self.assertNotIn('List', result['groups'])
        self.assertFalse(result['allFunctionGroupsMeasured'])
        self.assertEqual(result['modelStatus'], 'LOWER_BOUND_EXCEEDS_BUDGET')

    def test_invalid_extra_costs_safety_and_burst_are_rejected(self):
        for kwargs in ({'safety_fraction': 0}, {'safety_fraction': 1.01},
                       {'extra_per_minute': {'Set': -1}},
                       {'extra_per_minute': {'Unknown': 1}},
                       {'burst_credits': {'Set': True}}, {'burst_credits': {'Set': float('inf')}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                scenario(self.sample(), users=25, active_users=1, cycles_per_hour=60, **kwargs)

    def pair(self):
        import copy
        value = dict(self.sample(), mode='before', commandCount=8,
                     logicalSha256='a' * 64, publicRepliesSha256='b' * 64,
                     remainingCheckpointKeys=0)
        return {'input': 'same-fixture', 'before': value, 'after': copy.deepcopy(value)}

    def test_json_and_log_comparisons_preserve_pair_identity(self):
        import json
        pair = self.pair()
        self.assertEqual(parse_comparisons(json.dumps({'comparisons': [pair],
            'changedInputsDuringRun': []})), [pair])
        self.assertEqual(parse_comparisons('prefix\nREPLAY_CYCLE_COMPARISON ' + json.dumps(pair)), [pair])

    def test_changed_inputs_unequal_work_and_duplicate_rows_are_not_valid_comparisons(self):
        import copy
        import json
        pair = self.pair()
        for field, replacement in [('logicalSha256', 'c' * 64),
                                    ('publicRepliesSha256', 'd' * 64), ('commandCount', 7),
                                    ('commandCount', True), ('commandCount', 8.5)]:
            bad = copy.deepcopy(pair)
            bad['after'][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse_comparisons(json.dumps({'comparisons': [bad]}))
        for bad in ({'comparisons': [pair], 'changedInputsDuringRun': ['producer.mlua']},
                    {'comparisons': [pair, pair]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_comparisons(json.dumps(bad))

    def test_evidence_source_changes_include_new_and_deleted_inputs(self):
        self.assertEqual(changed_sources({'unchanged': 'a', 'old': 'b', 'edit': 'c'},
                                         {'unchanged': 'a', 'new': 'd', 'edit': 'e'}),
                         ['edit', 'new', 'old'])

    def test_producer_manifest_is_compared_to_current_bytes_not_just_its_presence(self):
        import hashlib
        import json
        name = 'tools/msw/probes/credit_capacity_scenario.py'
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        result = capacity.source_status(json.dumps({'sourceHashes': {name: digest}}))
        self.assertTrue(result['currentSourceVerified'])
        self.assertEqual(result['status'], 'CURRENT')
        changed = ('0' if digest[0] != '0' else '1') + digest[1:]
        result = capacity.source_status(json.dumps({'sourceHashes': {name: changed}}))
        self.assertFalse(result['currentSourceVerified'])
        self.assertEqual(result['changedProducerInputs'], [name])
        self.assertFalse(capacity.source_status('{}')['currentSourceVerified'])
        self.assertFalse(capacity.source_status('historical log')['currentSourceVerified'])

    def test_current_capacity_cli_rejects_stale_or_missing_manifest_before_output(self):
        import contextlib
        import io
        import json
        from unittest.mock import patch
        raw = json.dumps({'comparisons': [self.pair()]}).encode('utf-8')
        for status in ('STALE_PRODUCER_INPUTS', 'PRODUCER_HASHES_NOT_SUPPLIED',
                       'LOG_HAS_NO_PRODUCER_HASH_MANIFEST'):
            with self.subTest(status=status), \
                    patch.object(sys, 'argv', ['capacity', 'input.json', '--require-current-source',
                                              '--output', 'must-not-be-written.json']), \
                    patch.object(capacity, 'read_input', return_value=raw), \
                    patch.object(capacity, 'source_status', return_value={
                        'status': status, 'currentSourceVerified': False}), \
                    patch.object(Path, 'open', side_effect=AssertionError('invalid evidence wrote output')), \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as failure:
                capacity.main()
            self.assertEqual(failure.exception.code, 2)

    def test_full_producer_namespace_detects_added_and_deleted_files_after_measurement(self):
        import json
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory, patch.object(capacity, 'ROOT', Path(directory)):
            root = Path(directory)
            (root / 'RootDesk').mkdir()
            old = root / 'RootDesk/Old.mlua'
            old.write_text('old producer', encoding='utf-8')
            document = {'producerManifestKind': capacity.PRODUCER_MANIFEST_KIND,
                        'sourceHashes': capacity.producer_hashes()}
            self.assertTrue(capacity.source_status(json.dumps(document))['currentSourceVerified'])
            new = root / 'RootDesk/New.mlua'
            new.write_text('new producer', encoding='utf-8')
            old.unlink()
            status = capacity.source_status(json.dumps(document))
            self.assertFalse(status['currentSourceVerified'])
            self.assertEqual(status['changedProducerInputs'], ['RootDesk/New.mlua', 'RootDesk/Old.mlua'])

    def test_current_capacity_cli_preserves_partial_scope_and_historical_opt_out(self):
        import contextlib
        import io
        import json
        from unittest.mock import patch
        raw = json.dumps({'comparisons': [self.pair()]}).encode('utf-8')
        for require_current in (False, True):
            args = ['capacity', 'input.json', '--users', '25', '--active-users', '1',
                    '--cycles-per-hour', '1']
            if require_current:
                args.append('--require-current-source')
            output = io.StringIO()
            with patch.object(sys, 'argv', args), patch.object(capacity, 'read_input', return_value=raw), \
                    patch.object(capacity, 'source_status', return_value={
                        'status': 'CURRENT' if require_current else 'PRODUCER_HASHES_NOT_SUPPLIED',
                        'currentSourceVerified': require_current}), contextlib.redirect_stdout(output):
                capacity.main()
            report = json.loads(output.getvalue())
            self.assertEqual(report['currentSourceRequired'], require_current)
            self.assertFalse(report['operationalPassClaimed'])
            self.assertEqual(report['results'][0]['after']['missingCoverage'],
                             ['native login and reward settlement'])

    def test_catalog_summary_must_be_terminal_and_match_real_suite_rows(self):
        import copy
        import json
        result = {'ok': True, 'suite': 'all', 'scope': 'host-only; Maker verification is separate',
                  'passed': 1, 'total': 1, 'makerNotRun': [],
                  'suites': [{'file': 'tools/msw/tests/storage/example.py', 'ok': True, 'exitCode': 0}]}
        self.assertEqual(parse_catalog_summary('earlier ordinary log\n' + json.dumps(result, indent=2)), result)
        for patch in ({'passed': 2}, {'total': 2}, {'ok': 1}, {'passed': True},
                      {'suites': [result['suites'][0], result['suites'][0]]}):
            bad = copy.deepcopy(result)
            bad.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                parse_catalog_summary(json.dumps(bad, indent=2))
        with self.assertRaises(ValueError):
            parse_catalog_summary('Ran 110 tests; OK')
        with self.assertRaises(ValueError):
            parse_catalog_summary(json.dumps(result, indent=2) + '\nunfinished subsequent run')
        encoded = json.dumps(result, indent=2)
        self.assertEqual(parse_catalog_summary(encoded, requested_suite='all',
            expected_files=['tools/msw/tests/storage/example.py'], expected_maker_files=[]), result)
        for kwargs in ({'requested_suite': 'storage'},
                       {'expected_files': ['tools/msw/tests/storage/example.py', 'missing.py']},
                       {'expected_maker_files': ['maker_not_run.lua']}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                parse_catalog_summary(encoded, **kwargs)
        bad = copy.deepcopy(result)
        bad['suites'][0]['exitCode'] = 1
        with self.assertRaises(ValueError):
            parse_catalog_summary(json.dumps(bad, indent=2))


if __name__ == '__main__':
    unittest.main(verbosity=2)
