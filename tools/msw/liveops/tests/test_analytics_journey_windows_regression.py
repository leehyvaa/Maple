"""Exercise funnel maturity and per-user time through the real import boundary.

Only synthetic registered events and temporary SQLite files are used. Expected
counts follow the existing analytics plan's user/time-window contracts.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, open_ready


def event(name, identity, subject, when, payload, **extra):
    return dict(event_name=name, event_version=1, event_id=identity,
                source_authority='CLIENT_REPORTED' if name == 'activity_window' else 'SERVER_COMMITTED',
                subject_ref=subject, occurred_at_utc_ms=when, payload=payload, **extra)


def batch(identity, events, world='test-world'):
    return dict(kind='DE_ANALYTICS_BATCH', schemaVersion=1, batchId=identity,
                worldId=world, environment='MAKER', producerBootId='test-boot', events=events)


def window(identity, subject, start, end, connection='connection'):
    return event('activity_window', identity, subject, end,
                 dict(start_ms=start, end_ms=end, active_ms=end - start,
                      watching_ms=0, idle_ms=0, unknown_ms=0), connection_id=connection)


def created(subject, when):
    return event('account_created', 'created-' + subject, subject, when,
                 dict(created_at_utc_ms=when))


def started(subject, when):
    return event('expedition_entry_result', 'started-' + subject, subject, when,
                 dict(dungeon_id='d', mode='STANDARD', run_id='run-' + subject, outcome='STARTED'))


class JourneyWindowRegressionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'analytics.sqlite'

    def load(self, documents, as_of=1000):
        import_documents(self.path, documents, 'ANALYTICS',
                         'journey-window-regression-key-32chars', as_of=as_of)
        self.db = open_ready(self.path)
        self.addCleanup(self.db.close)

    def funnel(self, **filters):
        return calculate(self.db, 'journey_funnel',
                         dict(steps=['account_created', 'expedition_started'], **filters))

    def test_two_users_playing_simultaneously_keep_both_users_time(self):
        self.load([batch('two-users', [window('a', 'u', 0, 60), window('b', 'v', 0, 60)])])
        result = calculate(self.db, 'activity_windows')
        self.assertEqual(result['summary']['union_ms'], 120)
        self.assertEqual(result['summary']['raw_sum_ms'], 120)
        self.assertNotIn('UNION_NOT_SUM', result['quality_flags'])

    def test_overlapping_connections_for_one_user_are_still_unioned(self):
        self.load([batch('one-user', [window('a', 'u', 0, 60, 'c1'), window('b', 'u', 30, 90, 'c2')])])
        result = calculate(self.db, 'activity_windows')
        self.assertEqual(result['summary']['union_ms'], 90)
        self.assertEqual(result['summary']['raw_sum_ms'], 120)
        self.assertIn('UNION_NOT_SUM', result['quality_flags'])

    def test_reconnected_user_union_is_added_to_other_users_time(self):
        self.load([batch('mixed-users', [window('a', 'u', 0, 60, 'c1'),
                                        window('b', 'u', 30, 90, 'c2'), window('c', 'v', 0, 60)])])
        result = calculate(self.db, 'activity_windows')
        self.assertEqual(result['summary']['union_ms'], 150)
        self.assertEqual(result['summary']['raw_sum_ms'], 180)

    def test_same_profile_in_separate_worlds_is_not_one_time_owner(self):
        self.load([batch('a', [window('w', 'u', 0, 60)], world='world-a'),
                   batch('b', [window('w', 'u', 0, 60)], world='world-b')])
        self.assertEqual(calculate(self.db, 'activity_windows')['summary']['union_ms'], 120)

    def test_subject_filter_retains_single_user_union_and_does_not_mutate_data(self):
        self.load([batch('filter', [window('a', 'u', 0, 60), window('b', 'u', 30, 90),
                                   window('c', 'v', 0, 60)])])
        subject = self.db.execute('SELECT subject_key FROM activity_windows WHERE end_ms=90').fetchone()[0]
        before = logical_fingerprint(self.db)
        result = calculate(self.db, 'activity_windows', {'subject_key': subject})
        self.assertEqual(result['summary']['union_ms'], 90)
        self.assertEqual(result['summary']['raw_sum_ms'], 120)
        self.assertEqual(logical_fingerprint(self.db), before)

    def test_reversed_arrival_and_duplicate_event_do_not_add_time(self):
        first = window('a', 'u', 0, 60)
        self.load([batch('order', [window('b', 'u', 30, 90), window('c', 'v', 0, 60), first]),
                   batch('retry', [first])])
        result = calculate(self.db, 'activity_windows')
        self.assertEqual(result['summary']['union_ms'], 150)
        self.assertEqual(result['summary']['raw_sum_ms'], 180)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM activity_windows').fetchone()[0], 3)

    def test_unidentified_windows_are_not_invented_users(self):
        self.load([batch('unknown', [window('a', 'u', 0, 60), window('b', None, 60, 120)])])
        result = calculate(self.db, 'activity_windows')
        self.assertEqual(result['summary']['union_ms'], 60)
        self.assertEqual(result['summary']['raw_sum_ms'], 120)
        self.assertEqual(result['summary']['unattributed_raw_ms'], 60)
        self.assertEqual(result['unknown_count'], 1)
        self.assertIn('ACTIVITY_SUBJECT_UNKNOWN', result['quality_flags'])

    def test_only_unidentified_windows_leave_user_time_unknown(self):
        self.load([batch('only-unknown', [window('a', None, 0, 60), window('b', '', 30, 90)])])
        result = calculate(self.db, 'activity_windows')
        self.assertIsNone(result['summary']['union_ms'])
        self.assertEqual(result['summary']['raw_sum_ms'], 120)
        self.assertEqual(result['summary']['unattributed_raw_ms'], 120)
        self.assertEqual(result['unknown_count'], 2)

    def test_unconverted_user_with_open_window_is_immature(self):
        self.load([batch('recent', [created('u', 100)])], as_of=150)
        result = self.funnel(window_ms=100)
        self.assertEqual([row['users'] for row in result['rows']], [1, 0])
        self.assertEqual(result['summary']['immature_users'], 1)

    def test_completed_and_expired_users_are_not_immature(self):
        self.load([batch('maturity', [created('old', 10), created('recent', 100),
                                     created('done', 100), started('done', 120)])], as_of=150)
        result = self.funnel(window_ms=100)
        self.assertEqual([row['users'] for row in result['rows']], [3, 1])
        self.assertEqual(result['summary']['immature_users'], 1)
        self.assertEqual(result['summary']['median_converted_ms'], 20)

    def test_exact_window_end_is_mature(self):
        self.load([batch('deadline', [created('u', 100)])], as_of=200)
        self.assertEqual(self.funnel(window_ms=100)['summary']['immature_users'], 0)

    def test_no_declared_window_does_not_invent_a_maturity_deadline(self):
        self.load([batch('no-window', [created('u', 100)])], as_of=150)
        self.assertEqual(self.funnel()['summary']['immature_users'], 0)

    def test_user_without_first_step_is_not_in_the_maturity_population(self):
        self.load([batch('missing-first', [created('new', 100), started('legacy', 110)])], as_of=150)
        result = self.funnel(window_ms=100)
        self.assertEqual([row['users'] for row in result['rows']], [1, 0])
        self.assertEqual(result['summary']['immature_users'], 1)

    def test_period_filter_and_repeated_query_preserve_maturity(self):
        self.load([batch('period', [created('old', 10), created('new', 100), created('outside', 200)])], as_of=150)
        before = logical_fingerprint(self.db)
        result = self.funnel(window_ms=100, from_utc_ms=100, to_utc_ms=200)
        self.assertEqual([row['users'] for row in result['rows']], [1, 0])
        self.assertEqual(result['summary']['immature_users'], 1)
        self.assertEqual(result, self.funnel(window_ms=100, from_utc_ms=100, to_utc_ms=200))
        self.assertEqual(logical_fingerprint(self.db), before)


if __name__ == '__main__':
    unittest.main()
