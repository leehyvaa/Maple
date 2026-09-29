"""Dataset provenance through real imports, queries and package round trips.

Only synthetic registered documents and temporary SQLite files are used. The
contract is identity of final logical data plus its analysis context, not the
output filename or the number of imported records.
"""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_contracts import ContractError, DAY_MS
from analytics_export import build_package, export_sqlite_from_package, html_report
from analytics_http import Viewer
from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, meta_map, open_ready
from collector import Archive


SECRET = 'dataset-identity-synthetic-test-key-32'


def document(subject='synthetic-user', created=100):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': 'synthetic-batch',
        'worldId': 'test-world', 'environment': 'MAKER', 'producerBootId': 'test-boot',
        'events': [{'event_name': 'account_created', 'event_version': 1,
                    'event_id': 'created', 'source_authority': 'SERVER_COMMITTED',
                    'subject_ref': subject, 'occurred_at_utc_ms': created,
                    'payload': {'created_at_utc_ms': created}}],
    }


class DatasetIdentityRegressionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def load(self, directory, documents, *, filename='analytics.sqlite',
             profile='ANALYTICS', as_of=100):
        path = self.root / directory / filename
        imported = import_documents(path, documents, profile, SECRET, as_of=as_of)
        db = open_ready(path)
        self.addCleanup(db.close)
        return path, imported, db

    def test_different_corpora_with_equal_filename_and_counts_have_distinct_ids(self):
        _, first, one = self.load('a', [document('synthetic-a')])
        _, second, two = self.load('b', [document('synthetic-b')])
        self.assertEqual(first['counts'], second['counts'])
        self.assertNotEqual(logical_fingerprint(one), logical_fingerprint(two))
        self.assertNotEqual(first['package_id'], second['package_id'])

    def test_saved_fingerprint_includes_final_import_quality_records(self):
        _, imported, db = self.load('final', [document()])
        quality = {row['reason']: row['count'] for row in db.execute(
            "SELECT reason,count FROM quality_intervals WHERE channel='import'")}
        self.assertEqual(quality, {key.upper(): value for key, value in imported['counts'].items()})
        self.assertEqual(meta_map(db)['logical_fingerprint'], logical_fingerprint(db))

    def test_identical_data_is_stable_across_filename_and_finalization_time(self):
        with patch('analytics_store.time.time', return_value=1000):
            _, first, one = self.load('first', [document()], filename='first.sqlite')
        with patch('analytics_store.time.time', return_value=2000):
            _, second, two = self.load('second', [document()], filename='renamed.sqlite')
        self.assertNotEqual(meta_map(one)['finalized_at_ms'], meta_map(two)['finalized_at_ms'])
        self.assertEqual(logical_fingerprint(one), logical_fingerprint(two))
        self.assertEqual(first['package_id'], second['package_id'])

    def test_changed_as_of_changes_identity_when_retention_maturity_changes(self):
        _, first, one = self.load('early', [document()], as_of=100)
        _, second, two = self.load('late', [document()], as_of=2 * DAY_MS)
        self.assertEqual(logical_fingerprint(one), logical_fingerprint(two))
        self.assertEqual(calculate(one, 'retention')['rows'][0]['d1'], 'IMMATURE')
        self.assertEqual(calculate(two, 'retention')['rows'][0]['d1'], 0)
        self.assertNotEqual(first['package_id'], second['package_id'])

    def test_profile_remains_part_of_identity_even_with_no_subject_records(self):
        _, first, one = self.load('analytics', [], profile='ANALYTICS')
        _, second, two = self.load('owner', [], profile='OWNER_INSPECTION')
        self.assertEqual(logical_fingerprint(one), logical_fingerprint(two))
        self.assertNotEqual(meta_map(one)['identity_policy_version'], meta_map(two)['identity_policy_version'])
        self.assertNotEqual(first['package_id'], second['package_id'])

    def test_quality_changes_are_reflected_without_duplicating_user_facts(self):
        source = document()
        _, first, one = self.load('once', [source])
        _, second, two = self.load('retried', [source, copy.deepcopy(source)])
        self.assertEqual(second['counts']['duplicate'], 1)
        self.assertEqual(calculate(one, 'overview')['summary']['new_users'], 1)
        self.assertEqual(calculate(two, 'overview')['summary']['new_users'], 1)
        self.assertNotEqual(first['package_id'], second['package_id'])
        self.assertEqual(meta_map(two)['logical_fingerprint'], logical_fingerprint(two))

    def test_viewer_and_html_report_use_the_current_dataset_identity(self):
        first_path, first, _ = self.load('first', [document('synthetic-a')])
        second_path, second, _ = self.load('second', [document('synthetic-b')])
        viewer = Viewer(ROOT, first_path, idle_seconds=0)
        before = viewer.query({'metric_id': 'overview'})
        viewer.data_path = second_path
        after = viewer.query({'metric_id': 'overview'})
        self.assertEqual(before['package_id'], first['package_id'])
        self.assertEqual(after['package_id'], second['package_id'])
        self.assertNotEqual(before['package_id'], after['package_id'])
        self.assertIn('package=' + after['package_id'], html_report(after))

    def test_package_manifest_reopened_database_and_report_share_final_identity(self):
        identities = []
        for index in range(2):
            source = self.root / f'collector-{index}.sqlite'
            Archive(source).ingest(document(f'synthetic-{index}'))
            original = source.read_bytes()
            package = self.root / f'package-{index}.zip'
            built = build_package(source, package, 'ANALYTICS', SECRET, 'test-world', 'MAKER', ROOT)
            self.assertEqual(source.read_bytes(), original)
            destination = self.root / f'reopened-{index}.sqlite'
            reopened = export_sqlite_from_package(package, destination)
            db = open_ready(destination)
            try:
                metadata = meta_map(db)
                result = calculate(db, 'overview')
                identity = built['manifest']['package_id']
                self.assertEqual(reopened['manifest']['package_id'], identity)
                self.assertEqual(metadata['package_id'], identity)
                self.assertEqual(result['package_id'], identity)
                self.assertEqual(metadata['logical_fingerprint'], logical_fingerprint(db))
                identities.append(identity)
            finally:
                db.close()
        self.assertNotEqual(identities[0], identities[1])

    def test_failed_import_preserves_previous_ready_file_and_identity(self):
        path, imported, db = self.load('preserved', [document()])
        db.close()
        original = path.read_bytes()
        invalid = document()
        invalid['events'][0]['payload']['created_at_utc_ms'] = 'invalid-time'
        with self.assertRaises(ContractError):
            import_documents(path, [invalid], 'ANALYTICS', SECRET)
        self.assertEqual(path.read_bytes(), original)
        reopened = open_ready(path)
        try:
            self.assertEqual(meta_map(reopened)['package_id'], imported['package_id'])
        finally:
            reopened.close()

    def test_input_and_ready_data_are_not_mutated_by_queries(self):
        source = document()
        original = copy.deepcopy(source)
        _, imported, db = self.load('readonly', [source])
        self.assertEqual(source, original)
        before = logical_fingerprint(db)
        metadata = meta_map(db)
        self.assertEqual(metadata['completion_state'], 'READY')
        self.assertEqual(metadata['package_id'], imported['package_id'])
        for metric in ('overview', 'retention', 'data_status'):
            calculate(db, metric)
        self.assertEqual(logical_fingerprint(db), before)
        self.assertEqual(meta_map(db), metadata)


if __name__ == '__main__':
    unittest.main()
