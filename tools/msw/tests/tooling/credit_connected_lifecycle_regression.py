"""Actual account lifecycle comparison; native MSW acceptance remains separate."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))

import credit_authored_exploration_flow_probe as authored
import credit_capacity_scenario as capacity
import credit_full_flow_probe as probe


class ConnectedLifecycleRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.build_actual_lifecycle_report(strategy='FAST')

    def test_actual_bootstrap_and_full_cold_restore_keep_thirteen_domains(self):
        report = self.report
        self.assertTrue(report['accountContinuityProven'])
        self.assertTrue(report['automaticAccountBoundariesConnected'])
        for name in ('firstLogin',):
            login = report['common'][name]
            self.assertTrue(login['requestReady'])
            self.assertTrue(login['contentValidation']['ok'])
            self.assertEqual(13, login['hydratedDomainCount'])
            self.assertEqual(4, login['loginHookCount'])
        self.assertEqual(0, report['common']['preDispatchExtraReconnects'])
        codec = probe.CodecMeter()
        for branch in report['_branches'].values():
            self.assertEqual(13, len(branch['logical']))
            expanded = codec.expand_physical(branch['records'])
            self.assertEqual(set(branch['logical']), set(expanded))
            probe._assert_all_domain_values(branch['logical'],
                {key: codec.decode(key, raw) for key, raw in expanded.items()},
                'test physical account bundle contents')
            self.assertEqual(13, branch['settlement']['storage']['durableInput']['existingCount'])
            self.assertEqual(0, branch['settlement']['storage']['durableInput']['filledCount'])
        for row in (report['comparisons'][0]['before'], report['comparisons'][0]['after']):
            self.assertTrue(row['fullColdBootstrap']['requestReady'])
            self.assertEqual(13, row['fullColdBootstrap']['domainCount'])
            self.assertTrue(row['fullColdBootstrap']['all13BeforeAndAfterHooksEqual'])
            self.assertTrue(row['fullColdBootstrap']['storedDomainBytesUnchanged'])
            self.assertTrue(row['coldRetainedArchive']['completeSavedArchiveEqual'])
            self.assertTrue(row['coldRetainedArchive']['accountUnchanged'])
            self.assertGreater(row['coldRetainedArchive']['storage']['totals']['Get'], 0)

    def test_same_commands_rng_rewards_receipts_and_history_are_preserved(self):
        self.assertTrue(all(self.report['equality'].values()), self.report['equality'])
        pair = self.report['comparisons'][0]
        self.assertGreater(pair['after']['steps'], 0)
        self.assertEqual(pair['before']['battleCount'], pair['after']['battleCount'])
        self.assertEqual(pair['before']['ackCount'], pair['after']['ackCount'])
        for row in (pair['before'], pair['after']):
            self.assertTrue(row['historyEntryPresent'])
            self.assertTrue(row['factDrainExecuted'])
            self.assertTrue(row['terminalJobRemoved'])
        probe._assert_all_domain_values(self.report['_branches']['external']['logical'],
                                       self.report['_branches']['inline']['logical'], 'test final')

    def test_normal_path_uses_actual_user_leave_without_rewinding_for_failure(self):
        self.assertTrue(self.report['normalAndFailureBranchesSeparated'])
        for branch in self.report['_branches'].values():
            self.assertEqual({'executed': False}, branch['live']['coldReconnect'])
            diagnostic = branch['settlement']['failureRetry']
            self.assertEqual({'executed': False}, branch['settlement']['duplicateClaim'])
            self.assertEqual({'executed': False}, branch['settlement']['ack']['duplicate'])
            self.assertFalse(diagnostic['executed'])
            self.assertNotIn('retryAll13LogicalEqualSuccess', diagnostic)
            events = branch['settlement']['storage']['events'] + branch['settlement']['ack']['events']
            self.assertTrue(events)
            self.assertFalse(any('FAILURE' in row.get('phase', '') or 'RETRY' in row.get('phase', '')
                                 for row in events))
        for row in (self.report['comparisons'][0]['before'], self.report['comparisons'][0]['after']):
            self.assertTrue(row['leave']['actualUserLeaveHandlerExecuted'])
            self.assertTrue(row['leave']['synchronousFlushSucceeded'])
            self.assertFalse(row['leave']['dirtyAfterLeave'])
            self.assertFalse(row['leave']['requestReadyAfterLeave'])

    def test_normal_costs_are_disjoint_and_independent_groups_sum_exactly(self):
        common = self.report['common']['totals']
        for row in (self.report['comparisons'][0]['before'], self.report['comparisons'][0]['after']):
            branch = probe._connected_cost(*row['byPhase'].values())
            self.assertEqual(row['branchCosts'], branch)
            self.assertEqual(row['totals'], probe._connected_cost(common, branch))
            self.assertEqual(row['cycleOnlyTotals'],
                             probe._connected_cost(self.report['common']['dispatchCosts'], branch))
            self.assertGreater(row['totals']['ListSorted'], 0)
            self.assertGreater(row['byPhase']['actualFullColdBootstrap']['Get'], 0)
            self.assertGreater(row['byPhase']['settlementOperationalReads']['Get'], 0)
        pair = self.report['comparisons'][0]
        for group in ('Get', 'Set', 'Delete', 'ListSorted'):
            self.assertLessEqual(pair['after']['totals'][group], pair['before']['totals'][group])
        self.assertTrue(self.report['creditModel']['independentGroups'])
        self.assertEqual(2, self.report['creditModel']['transactMultiplier'])

    def test_json_transport_order_is_not_content_but_no_field_can_be_dropped(self):
        left = {'ok': True, 'version': 7, 'payloadJson': '{"reward":0,"used":false}'}
        right = {'ok': True, 'version': 7, 'payloadJson': '{"used":false,"reward":0}'}
        self.assertNotEqual(left, right)
        self.assertEqual(probe.sha_json_value(probe._response_value(left)),
                         probe.sha_json_value(probe._response_value(right)))
        for changed in ({**right, 'version': 8}, {**right, 'payloadJson': '{"reward":false,"used":false}'},
                        {**right, 'payloadJson': '{"reward":0}'}, {**right, 'additional': 'value'}):
            self.assertNotEqual(probe.sha_json_value(probe._response_value(left)),
                                probe.sha_json_value(probe._response_value(changed)))

    def test_unused_shared_records_cannot_disappear_during_runtime_handoff(self):
        before = {'GLOBAL:snapshots': {'unused': 'private-raw'}, 'SORTABLE:index': {'entry': 1}}
        probe._assert_shared_read_only(before, {**before, 'GLOBAL:new-empty': {}}, 'empty handle')
        for changed in ({'SORTABLE:index': {'entry': 1}},
                        {**before, 'GLOBAL:snapshots': {}},
                        {**before, 'SORTABLE:index': {'entry': 2}}):
            with self.assertRaises(AssertionError):
                probe._assert_shared_read_only(before, changed, 'strict shared handoff')

    def test_host_trace_never_upgrades_missing_native_or_shared_work_to_acceptance(self):
        self.assertTrue(self.report['hostOnly'])
        self.assertFalse(self.report['nativeDataStorageExecuted'])
        self.assertFalse(self.report['operationalPassClaimed'])
        self.assertFalse(self.report['fullFlowComplete'])
        self.assertTrue(self.report['comparisons'][0]['after']['excludedPhases'])
        public = {key: value for key, value in self.report.items() if not key.startswith('_')}
        serialized = json.dumps(public, sort_keys=True)
        for branch in self.report['_branches'].values():
            self.assertNotIn(branch['live']['jobId'], serialized)
            self.assertNotIn(branch['live']['squadId'], serialized)
        for field in ('"payloadJson"', '"logicalJson"', '"_branches"', '"_corpus"'):
            self.assertNotIn(field, serialized)
        comparisons = capacity.parse_comparisons(serialized)
        self.assertEqual(1, len(comparisons))
        self.assertTrue(capacity.source_status(serialized)['currentSourceVerified'])

    def test_exact_stored_handoff_rejects_mismatch_before_dispatch(self):
        corpus = {'logical': {'A': '{}'}, 'stored': {'A': '{}'}}
        for records in ({}, {'A': '[]'}, {'A': '{}', 'x' * 101: '{}'}, {'A': '{}', 'B': 'x' * 300001}):
            with self.assertRaises(ValueError):
                authored._measure_connected_dispatch(None, '{}', 'BOSS', corpus,
                                                     pre_dispatch_records=records)

    def test_all_domain_comparison_does_not_hide_missing_or_changed_fields(self):
        before = {str(index): '{"value":false,"nested":{"jobId":"same"}}' for index in range(13)}
        probe._assert_all_domain_values(before, dict(before), 'identity')
        for changed in ({key: raw for key, raw in before.items() if key != '0'},
                        {**before, '0': '{"value":0,"nested":{"jobId":"same"}}'},
                        {**before, '0': '{"value":false,"nested":{"jobId":"different"}}'}):
            with self.assertRaises(AssertionError):
                probe._assert_all_domain_values(before, changed, 'strict boundary')


if __name__ == '__main__':
    unittest.main(verbosity=2)
