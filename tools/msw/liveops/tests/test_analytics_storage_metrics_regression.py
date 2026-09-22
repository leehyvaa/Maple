"""Real health-document import and query, with synthetic diagnostic snapshots.

The shapes follow DiagnosticLogLogic.StorageMetricsSnapshot and the explicit
omittedStorageBuckets field in LiveOpsObservationLogic.Snapshot. No native I/O
or platform billing is measured by these tests.
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, open_ready


def health(identity, when, counts, instance=101, generation=1, world='w', omitted=0):
    methods = [('GetAndWait', 'Get'), ('TransactSetByInfoAndWait', 'Set'), ('Activity', 'Observation')]
    return {'kind': 'DE_LIVEOPS_HEALTH', 'schemaVersion': 1, 'sampleId': identity,
            'worldId': world, 'environment': 'MAKER', 'observedAtUtcMs': when,
            'groups': [], 'omittedStorageBuckets': omitted,
            'storage': {'schemaVersion': 1, 'generation': generation,
                        'instanceToken': instance, 'instanceTokenKnown': instance is not None,
                        'buckets': [dict(methodName=method, group=group, attempts=count)
                                    for (method, group), count in zip(methods, counts)]}}


class StorageMetricRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'analytics.sqlite'

    def load(self, documents):
        self.documents = copy.deepcopy(documents)
        import_documents(self.path, documents, 'ANALYTICS', 'storage-metric-synthetic-key-32', as_of=1000)
        self.assertEqual(documents, self.documents)
        self.db = open_ready(self.path)
        self.addCleanup(self.db.close)

    def quality(self, filters=None):
        return calculate(self.db, 'technical_quality', filters)

    def test_sums_native_buckets_and_excludes_zero_io_activity(self):
        self.load([health('a', 100, [10, 20, 100]), health('b', 200, [15, 27, 900])])
        totals = [row[0] for row in self.db.execute('SELECT cumulative FROM metric_windows ORDER BY observed_at_ms')]
        self.assertEqual(totals, [30, 42])
        self.assertEqual(self.quality()['summary']['storage_delta'], 12)

    def test_new_bucket_does_not_reset_the_total_to_that_bucket(self):
        self.load([health('a', 100, [10]), health('b', 200, [12, 1])])
        self.assertEqual(self.quality()['summary']['storage_delta'], 3)

    def test_interleaved_servers_are_independent_cumulative_streams(self):
        self.load([health('a1', 100, [10], instance=101), health('b1', 110, [100], instance=202),
                   health('a2', 200, [15], instance=101), health('b2', 210, [107], instance=202)])
        self.assertEqual(self.quality()['summary']['storage_delta'], 12)

    def test_same_instance_token_in_different_worlds_is_not_one_stream(self):
        self.load([health('a1', 100, [10], world='a'), health('b1', 110, [100], world='b'),
                   health('a2', 200, [15], world='a'), health('b2', 210, [107], world='b')])
        self.assertEqual(self.quality()['summary']['storage_delta'], 12)

    def test_period_uses_each_streams_own_prior_baseline_and_is_read_only(self):
        self.load([health('a1', 90, [10], instance=101), health('b1', 95, [100], instance=202),
                   health('a2', 100, [15], instance=101), health('b2', 150, [107], instance=202),
                   health('excluded', 200, [1000], instance=101)])
        before = logical_fingerprint(self.db)
        self.assertEqual(self.quality({'from_utc_ms': 100, 'to_utc_ms': 200})['summary']['storage_delta'], 12)
        self.assertEqual(logical_fingerprint(self.db), before)

    def test_generation_changes_and_counter_reversal_are_not_negative_usage(self):
        self.load([health('a', 100, [10]), health('b', 110, [15]),
                   health('reset', 120, [0], generation=2), health('c', 130, [4], generation=2),
                   health('reversed', 140, [2], generation=2), health('d', 150, [5], generation=2)])
        result = self.quality()
        self.assertEqual(result['summary']['storage_delta'], 12)
        self.assertIn('STORAGE_GENERATION_CHANGED', result['quality_flags'])
        self.assertIn('STORAGE_COUNTER_REVERSED', result['quality_flags'])

    def test_truncated_snapshot_does_not_create_a_false_drop_or_rebound(self):
        self.load([health('a', 100, [10, 20]), health('cut', 110, [15], omitted=1),
                   health('b', 120, [20, 30]), health('c', 130, [22, 31])])
        result = self.quality()
        self.assertEqual(result['summary']['storage_delta'], 3)
        self.assertIn('STORAGE_SNAPSHOT_INCOMPLETE', result['quality_flags'])

    def test_unknown_producer_is_not_joined_across_samples(self):
        self.load([health('a', 100, [10], instance=None), health('b', 110, [100], instance=None)])
        result = self.quality()
        self.assertIsNone(result['summary']['storage_delta'])
        self.assertIn('STORAGE_PRODUCER_UNKNOWN', result['quality_flags'])

    def test_dropped_page_observations_and_malformed_counts_are_incomplete(self):
        dropped = health('dropped', 110, [15])
        dropped['storage']['droppedPageObservations'] = 1
        malformed = health('invalid', 120, [True])
        self.load([health('a', 100, [10]), dropped, malformed])
        result = self.quality()
        self.assertIsNone(result['summary']['storage_delta'])
        self.assertIn('STORAGE_SNAPSHOT_INCOMPLETE', result['quality_flags'])
        totals = [row[0] for row in self.db.execute('SELECT cumulative FROM metric_windows ORDER BY observed_at_ms')]
        self.assertEqual(totals, [10, None, None])

    def test_baseline_absence_is_unknown_but_equal_complete_samples_mean_zero(self):
        self.load([health('a', 100, [10]), health('b', 110, [10])])
        result = self.quality({'to_utc_ms': 110})
        self.assertIsNone(result['summary']['storage_delta'])
        self.assertIn('STORAGE_BASELINE_MISSING', result['quality_flags'])
        self.assertEqual(self.quality({'from_utc_ms': 110})['summary']['storage_delta'], 0)

    def test_safe_raw_retains_only_typed_producer_and_bucket_evidence(self):
        doc = health('a', 100, [10, 20, 30], omitted=2)
        doc['storage']['private_field'] = 'DO_NOT_EXPORT_PRIVATE_VALUE'
        self.load([doc])
        raw = json.loads(self.db.execute('SELECT body_json FROM raw_records').fetchone()[0])
        self.assertEqual(raw.get('omittedStorageBuckets'), 2)
        self.assertEqual(raw['storage'].get('instanceToken'), 101)
        self.assertIs(raw['storage'].get('instanceTokenKnown'), True)
        self.assertEqual(raw['storage']['buckets'][2].get('methodName'), 'Activity')
        self.assertNotIn('DO_NOT_EXPORT_PRIVATE_VALUE', json.dumps(raw))


if __name__ == '__main__':
    unittest.main()
