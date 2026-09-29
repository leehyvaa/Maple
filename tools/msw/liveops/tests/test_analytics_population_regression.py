"""Import real event contracts and count users, not repeated character changes.

All identities and event values are synthetic test inputs; no game account or
collector database is accessed. XP amounts remain change-grain totals.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, open_ready


def event(name, identity, subject, when, payload):
    return {'event_name': name, 'event_version': 1, 'event_id': identity,
            'source_authority': 'SERVER_COMMITTED', 'subject_ref': subject,
            'occurred_at_utc_ms': when, 'payload': payload}


def xp(identity, subject, character, before, after, when=100):
    return event('character_xp_committed', identity, subject, when, {
        'character_id': character, 'source_xp': 30, 'applied_xp': 25,
        'level_before': before, 'level_after': after})


def batch(identity, events, world='test-world'):
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
            'worldId': world, 'environment': 'MAKER', 'producerBootId': 'test-boot',
            'events': events}


def run_events(subject, run, when):
    return [event('expedition_entry_result', run + ':start', subject, when, {
                'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': run, 'outcome': 'STARTED'}),
            event('settlement_committed', run + ':settle', subject, when + 1, {
                'run_id': run, 'settlement_id': run + ':receipt', 'outcome': 'SUCCESS'})]


class PopulationRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'analytics.sqlite'

    def load(self, documents):
        import_documents(self.path, documents, 'ANALYTICS',
                         'population-regression-test-key-32', as_of=1000)
        self.db = open_ready(self.path)
        self.addCleanup(self.db.close)

    def growth(self, filters=None):
        return calculate(self.db, 'growth_energy', dict(filters or {}, target_level=10))

    def test_two_characters_reaching_are_one_user_but_both_xp_changes_count(self):
        self.load([batch('multi-character', [xp('a', 'u', 'c1', 9, 10), xp('b', 'u', 'c2', 9, 10)])])
        result = self.growth()
        self.assertEqual(result['observed_users'], 1)
        self.assertEqual(result['summary']['reached'], 1)
        self.assertEqual(result['summary']['not_reached'], 0)
        self.assertEqual(result['rows'][0]['reached'], 1)
        self.assertEqual((result['summary']['source_xp'], result['summary']['applied_xp'],
                          result['summary']['capped_xp']), (60, 50, 10))

    def test_known_reach_is_not_reclassified_by_later_high_level_changes(self):
        self.load([batch('later-xp', [xp('a', 'u', 'c', 9, 10), xp('b', 'u', 'c', 10, 11, 110),
                                     xp('c', 'u', 'c', 11, 12, 120), xp('low', 'v', 'd', 2, 3)])])
        result = self.growth()
        self.assertEqual(result['summary']['reached'], 1)
        self.assertEqual(result['summary']['already_high_unknown_reach'], 0)
        self.assertEqual(result['summary']['not_reached'], 1)
        self.assertNotIn('HIGH_LEVEL_FIRST_SEEN_IS_NOT_REACH_DATE', result['quality_flags'])

    def test_repeated_high_level_observations_exclude_only_one_unknown_user(self):
        self.load([batch('already-high', [xp('a', 'u', 'c', 10, 11), xp('b', 'u', 'c', 11, 12),
                                         xp('low', 'v', 'd', 2, 3)])])
        result = self.growth()
        self.assertEqual(result['summary']['reached'], 0)
        self.assertEqual(result['summary']['already_high_unknown_reach'], 1)
        self.assertEqual(result['summary']['not_reached'], 1)
        self.assertIn('HIGH_LEVEL_FIRST_SEEN_IS_NOT_REACH_DATE', result['quality_flags'])

    def test_out_of_order_input_does_not_change_reach_classification(self):
        self.load([batch('reversed', [xp('later', 'u', 'c', 10, 11, 110),
                                     xp('first', 'u', 'c', 9, 10, 100)])])
        result = self.growth()
        self.assertEqual(result['summary']['reached'], 1)
        self.assertEqual(result['summary']['already_high_unknown_reach'], 0)

    def test_period_population_is_not_repaired_with_out_of_period_reach(self):
        self.load([batch('period', [xp('old', 'u', 'c', 9, 10, 99), xp('high', 'u', 'c', 10, 11, 100),
                                   xp('high-again', 'u', 'c', 11, 12, 150),
                                   xp('low', 'v', 'd', 1, 2, 150), xp('outside', 'v', 'd', 9, 10, 200)])])
        before = logical_fingerprint(self.db)
        result = self.growth({'from_utc_ms': 100, 'to_utc_ms': 200})
        self.assertEqual(result['observed_users'], 2)
        self.assertEqual((result['summary']['reached'], result['summary']['already_high_unknown_reach'],
                          result['summary']['not_reached']), (0, 1, 1))
        self.assertEqual(result['summary']['source_xp'], 90)
        self.assertEqual(logical_fingerprint(self.db), before)

    def test_missing_subject_is_not_a_user_but_xp_evidence_is_preserved(self):
        self.load([batch('no-subject', [xp('anonymous', None, 'c', 9, 10)])])
        result = self.growth()
        self.assertEqual(result['observed_users'], 0)
        self.assertEqual(result['summary']['reached'], 0)
        self.assertEqual(result['summary']['source_xp'], 30)

    def test_repeated_run_transition_counts_its_user_only_once(self):
        self.load([batch('repeat-runs', run_events('u', 'r1', 100) + run_events('u', 'r2', 110))])
        result = calculate(self.db, 'paths')
        counts = {row['edge']: row['users'] for row in result['rows']}
        self.assertEqual(result['observed_users'], 1)
        self.assertEqual(counts['expedition_entry_result->settlement_committed'], 1)
        self.assertEqual(counts['settlement_committed->expedition_entry_result'], 1)

    def test_shared_transition_counts_each_of_two_users_not_four_runs(self):
        self.load([batch('shared-runs', run_events('u', 'r1', 100) + run_events('u', 'r2', 110)
                         + run_events('v', 'r3', 100) + run_events('v', 'r4', 110))])
        result = calculate(self.db, 'paths')
        self.assertEqual(result['observed_users'], 2)
        self.assertTrue(all(row['users'] == 2 for row in result['rows']))

    def test_path_period_and_duplicate_import_keep_the_same_users(self):
        events = run_events('u', 'r1', 100) + run_events('u', 'r2', 110) + run_events('v', 'r3', 200)
        self.load([batch('period', events), batch('retry', events)])
        before = logical_fingerprint(self.db)
        result = calculate(self.db, 'paths', {'from_utc_ms': 100, 'to_utc_ms': 200})
        self.assertEqual(result['observed_users'], 1)
        self.assertTrue(all(row['users'] == 1 for row in result['rows']))
        self.assertEqual(logical_fingerprint(self.db), before)

    def test_same_profile_in_different_worlds_is_two_users(self):
        self.load([batch('first', [xp('a', 'u', 'c', 9, 10)] + run_events('u', 'r', 110), 'world-a'),
                   batch('second', [xp('a', 'u', 'c', 9, 10)] + run_events('u', 'r', 110), 'world-b')])
        self.assertEqual(self.growth()['summary']['reached'], 2)
        result = calculate(self.db, 'paths')
        self.assertEqual(result['observed_users'], 2)
        self.assertTrue(all(row['users'] == 2 for row in result['rows']))


if __name__ == '__main__':
    unittest.main()
