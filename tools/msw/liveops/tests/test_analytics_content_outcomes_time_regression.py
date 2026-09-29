"""Content outcome periods stay anchored to observed run starts."""
import copy
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analytics_metrics import calculate, result_csv
from analytics_store import import_documents, open_ready
from test_analytics_import_regression import PROFILE, SECRET, batch, event, private_documents, run_events


class ContentOutcomesTimeRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def load(self, documents, name):
        path = self.root / f'{name}.sqlite'
        import_documents(path, documents, 'OWNER_INSPECTION', SECRET, as_of=100)
        db = open_ready(path)
        self.addCleanup(db.close)
        return db

    def test_terminal_only_run_is_not_a_period_start_but_terminal_stays_observed(self):
        terminal = copy.deepcopy(run_events()[1])
        db = self.load([batch('terminal-only', [terminal])], 'terminal-only')
        projected = db.execute('SELECT started_at_ms,ended_at_ms,outcome FROM runs').fetchone()
        self.assertEqual((projected['started_at_ms'], projected['ended_at_ms'], projected['outcome']),
                         (None, 20, 'DEFEAT'))

        outside = calculate(db, 'content_outcomes', {'from_utc_ms': 30, 'to_utc_ms': 40})
        self.assertEqual(outside['rows'], [])

        unfiltered = calculate(db, 'content_outcomes')
        self.assertEqual(len(unfiltered['rows']), 1)
        row = unfiltered['rows'][0]
        self.assertEqual((row['starts'], row['defeat'], row['open']), (0, 1, 0))
        self.assertEqual(row['terminal_success_rate'], 0)
        self.assertIsNone(row['start_success_rate'])

    def test_known_start_keeps_start_cohort_period_semantics(self):
        db = self.load([batch('known-run', run_events())], 'known-run')
        included = calculate(db, 'content_outcomes', {'from_utc_ms': 5, 'to_utc_ms': 15})
        row = included['rows'][0]
        self.assertEqual((row['starts'], row['defeat'], row['open']), (1, 1, 0))

        terminal_time_only = calculate(db, 'content_outcomes', {'from_utc_ms': 15, 'to_utc_ms': 25})
        self.assertEqual(terminal_time_only['rows'], [])

    def test_unfiltered_mixed_population_does_not_use_unknown_start_success_in_start_rate(self):
        known_run = PROFILE + ':known-start'
        unknown_run = PROFILE + ':unknown-start'
        events = [
            event('expedition_entry_result', PROFILE + ':known-entry', 10,
                  dict(dungeon_id='UNKNOWN', mode='STANDARD', run_id=known_run, outcome='STARTED')),
            event('expedition_terminal', PROFILE + ':known-terminal', 11,
                  dict(run_id=known_run, outcome='SUCCESS')),
            event('expedition_terminal', PROFILE + ':unknown-terminal', 20,
                  dict(run_id=unknown_run, outcome='SUCCESS')),
        ]
        db = self.load([batch('mixed-start-knowledge', events)], 'mixed-start-knowledge')
        result = calculate(db, 'content_outcomes')
        self.assertEqual(len(result['rows']), 1)
        row = result['rows'][0]
        self.assertEqual((row['starts'], row['success']), (1, 2))
        self.assertEqual(row['terminal_success_rate'], 1)
        self.assertEqual(row['start_success_rate'], 1)

    def test_legacy_unknown_start_is_retained_unfiltered_and_signaled_when_period_excludes_it(self):
        export = copy.deepcopy(private_documents()[3])
        db = self.load([export], 'legacy-only')

        unfiltered = calculate(db, 'content_outcomes')
        self.assertEqual(len(unfiltered['rows']), 1)
        row = unfiltered['rows'][0]
        self.assertTrue(row['legacy'])
        self.assertEqual((row['starts'], row['defeat']), (0, 1))
        self.assertIn('LEGACY_RETAINED_SETTLEMENTS', unfiltered['quality_flags'])

        period = calculate(db, 'content_outcomes', {'from_utc_ms': 0, 'to_utc_ms': 200})
        self.assertEqual(period['rows'], [])
        self.assertIn('RUN_TIME_UNKNOWN_EXCLUDED', period['quality_flags'])
        self.assertEqual(period['summary']['excluded_unknown_time'], 1)
        self.assertEqual(period['summary']['excluded_legacy_time_unknown'], 1)


class ContentOutcomesVersionRegressionTests(unittest.TestCase):
    """Retained histories must not label mixed versions as the first version."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sequence = 0

    def history(self, identity, version, outcome, dungeon='dungeon-test'):
        run_id = PROFILE + ':' + identity
        entry = dict(runId=run_id, settlementId='settlement:' + run_id,
                     dungeonId=dungeon, settlementOutcome=outcome)
        if version is not None:
            entry['balanceVersion'] = version
        return dict(kind='DE_ACCOUNT_EXPORT', schemaVersion=1, worldId='w', environment='MAKER',
                    profileCode=PROFILE, exportId=identity, observedAtUtcMs=100, complete=True,
                    domains={'RunHistory': {'data': {'entries': {
                        'schemaVersion': 1, entry['settlementId']: entry}}}})

    def load(self, documents, profile):
        self.sequence += 1
        path = self.root / f'version-{self.sequence}.sqlite'
        original = copy.deepcopy(documents)
        import_documents(path, documents, profile, SECRET, as_of=100)
        self.assertEqual(documents, original)
        db = open_ready(path)
        self.addCleanup(db.close)
        return db

    def test_history_versions_stay_separate_in_either_delivery_order_and_csv(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for one_export in (False, True):
                for reverse in (False, True):
                    with self.subTest(profile=profile, one_export=one_export, reverse=reverse):
                        docs = [self.history('before-run', 'before-patch', 'SUCCESS'),
                                self.history('after-run', 'after-patch', 'DEFEAT')]
                        if reverse:
                            docs.reverse()
                        if one_export:
                            docs[0]['domains']['RunHistory']['data']['entries'].update(
                                docs[1]['domains']['RunHistory']['data']['entries'])
                            docs = docs[:1]
                        db = self.load(docs, profile)
                        self.assertEqual(db.execute('SELECT COUNT(*) FROM runs').fetchone()[0], 2)
                        result = calculate(db, 'content_outcomes')
                        self.assertEqual(len(result['rows']), 2)
                        rows = {row['balance_version']: row for row in result['rows']}
                        for version, success, defeat in (('before-patch', 1, 0), ('after-patch', 0, 1)):
                            row = rows[version]
                            self.assertTrue(row['legacy'])
                            self.assertEqual((row['starts'], row['success'], row['defeat']), (0, success, defeat))
                            self.assertEqual(row['terminal_success_rate'], success)
                            self.assertIsNone(row['start_success_rate'])
                            filtered = calculate(db, 'content_outcomes', {'balance_versions': [version]})
                            self.assertEqual(filtered['rows'], [row])
                        exported = list(csv.DictReader(io.StringIO(result_csv(result))))
                        self.assertEqual({row['balance_version'] for row in exported}, set(rows))
                        self.assertEqual(len(exported), 2)

    def test_history_with_missing_version_remains_separate_and_time_unknown(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for reverse in (False, True):
                with self.subTest(profile=profile, reverse=reverse):
                    docs = [self.history('known-run', 'known-patch', 'SUCCESS'),
                            self.history('unknown-run', None, 'DEFEAT')]
                    if reverse:
                        docs.reverse()
                    db = self.load(docs, profile)
                    result = calculate(db, 'content_outcomes')
                    self.assertEqual(len(result['rows']), 2)
                    rows = {row['balance_version']: row for row in result['rows']}
                    self.assertEqual((rows[None]['success'], rows[None]['defeat']), (0, 1))
                    self.assertEqual((rows['known-patch']['success'], rows['known-patch']['defeat']), (1, 0))
                    period = calculate(db, 'content_outcomes', {'from_utc_ms': 0, 'to_utc_ms': 200})
                    self.assertEqual(period['rows'], [])
                    self.assertEqual(period['summary']['excluded_legacy_time_unknown'], 2)

    def test_same_version_aggregates_but_other_dungeons_and_observed_runs_stay_separate(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            with self.subTest(profile=profile):
                db = self.load([
                    self.history('legacy-success', 'balance-test', 'SUCCESS'),
                    self.history('legacy-defeat', 'balance-test', 'DEFEAT'),
                    self.history('other-dungeon', 'balance-test', 'SUCCESS', dungeon='different-dungeon'),
                    batch('observed-run', run_events()),
                ], profile)
                result = calculate(db, 'content_outcomes', {'balance_versions': ['balance-test']})
                self.assertEqual(len(result['rows']), 3)
                rows = {(row['legacy'], row['dungeon_id']): row for row in result['rows']}
                retained = rows[(True, 'dungeon-test')]
                self.assertEqual((retained['starts'], retained['success'], retained['defeat']), (0, 1, 1))
                self.assertEqual(retained['terminal_success_rate'], 0.5)
                self.assertIsNone(retained['start_success_rate'])
                observed = rows[(False, 'dungeon-test')]
                self.assertEqual((observed['starts'], observed['success'], observed['defeat']), (1, 0, 1))
                self.assertEqual(observed['start_success_rate'], 0)
                other = rows[(True, 'different-dungeon')]
                self.assertEqual((other['success'], other['defeat']), (1, 0))
                filtered = calculate(db, 'content_outcomes', {'dungeon_ids': ['dungeon-test']})
                self.assertEqual(len(filtered['rows']), 2)


if __name__ == '__main__':
    unittest.main()
