"""Local shape privacy, bounded archive dedup and B2 export; no remote services."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storage_shapes import capture_shape, normalize_shape, shape_hash, export_shapes
import test_resilience_reporting as reporting_fixture


class StorageShapeCollectorTests(unittest.TestCase):
    def setUp(self):
        reporting_fixture.ResilienceCollectorTests.setUp(self)

    def doc(self, sample, shape, build='shape-build', env='PUBLISHED'):
        doc = reporting_fixture.ResilienceCollectorTests.doc(self, sample, build=build, env=env)
        doc['resilienceShapes'] = [shape]
        return doc

    def shape(self):
        return capture_shape('Resources', {'schemaVersion': 4, 'gold': 900, 'wallet': {'schemaVersion': 1, 'PRIVATE_ID': 70}})

    def test_value_changes_and_dynamic_ids_share_shape_and_archive_deduplicates_by_build_domain(self):
        first = self.shape()
        other = capture_shape('Resources', {'schemaVersion': 4, 'gold': 1, 'wallet': {'schemaVersion': 1, 'OTHER_PRIVATE_ID': 999}})
        self.assertEqual(shape_hash(first), shape_hash(other))
        self.archive.ingest(self.doc('first', first))
        self.archive.ingest(self.doc('second', other))
        self.archive.ingest(self.doc('second', other))
        with self.archive.connect() as db:
            rows = db.execute('SELECT observations,body FROM resilience_shapes').fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], 2)
        self.assertNotIn('PRIVATE_ID', rows[0][1])
        self.assertNotIn('OTHER_PRIVATE_ID', rows[0][1])
        self.assertEqual(export_shapes(self.archive, 'world', 'PUBLISHED', 'shape-build'), [{'shapeHash': shape_hash(first), 'shape': first}])

    def test_shape_build_environment_and_schema_are_separate_without_account_identity(self):
        shape = self.shape()
        for sample, build, env in [('one', 'a', 'MAKER'), ('two', 'a', 'PUBLISHED'), ('three', 'b', 'PUBLISHED')]:
            self.archive.ingest(self.doc(sample, shape, build, env))
        changed = dict(shape, schemaVersion=5, incomplete=True)
        self.archive.ingest(self.doc('four', changed, 'b'))
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM resilience_shapes').fetchone()[0], 4)
        self.assertEqual(len(export_shapes(self.archive, 'world', 'MAKER', 'a')), 1)
        self.assertEqual(len(export_shapes(self.archive, 'world', 'PUBLISHED', 'b')), 2)

    def test_private_keys_values_and_fake_paths_are_rejected_before_any_document_is_saved(self):
        private = 'PRIVATE_CANARY_45199'
        shapes = [dict(self.shape(), profileCode=private), dict(self.shape(), payload=private)]
        for field in ({'path': '$.' + private, 'valueType': 'string'},
                      {'path': '$.gold', 'valueType': private},
                      {'path': '$.gold', 'valueType': 'number', 'value': private},
                      {'path': '$', 'valueType': 'object', 'schemaVersion': private}):
            shapes.append(dict(self.shape(), fields=[field]))
        for index, shape in enumerate(shapes):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.archive.ingest(self.doc('bad' + str(index), shape))
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM resilience_shapes').fetchone()[0], 0)
        self.assertNotIn(private.encode(), self.path.read_bytes())

    def test_unknown_codec_and_unobserved_fields_are_incomplete_not_synthetic_support(self):
        shape = capture_shape('Resources', {'schemaVersion': 4, 'UNSEEN_PRIVATE_FIELD': 'raw'}, 'UNSEEN_CODEC')
        self.assertTrue(shape['incomplete'])
        self.assertEqual(shape['codec'], 'UNKNOWN')
        self.assertNotIn('UNSEEN', json.dumps(shape))
        self.archive.ingest(self.doc('incomplete', shape))
        self.assertTrue(export_shapes(self.archive, 'world', 'PUBLISHED', 'shape-build')[0]['shape']['incomplete'])
        with self.assertRaises(ValueError):
            normalize_shape(dict(shape, incomplete=False))

    def test_invalid_types_duplicate_paths_and_oversized_batch_fail_closed(self):
        for patch in ({'domain': []}, {'schemaVersion': True}, {'schemaVersion': 10**1000}, {'incomplete': 1}):
            with self.subTest(patch=list(patch)), self.assertRaises(ValueError):
                normalize_shape(dict(self.shape(), **patch))
        duplicate = self.shape();duplicate['fields'].append(copy.deepcopy(duplicate['fields'][0]))
        with self.assertRaises(ValueError):
            normalize_shape(duplicate)
        doc = self.doc('too-many', self.shape());doc['resilienceShapes'] *= 5
        with self.assertRaises(ValueError):
            self.archive.ingest(doc)
        unknown = capture_shape('Resources', {'schemaVersion': 99, 'gold': 1})
        self.assertTrue(unknown['incomplete'])
        with self.assertRaises(ValueError):
            normalize_shape(dict(unknown, incomplete=False))

    def test_local_cli_exports_only_explicit_world_environment_and_build_without_dispatch(self):
        self.archive.ingest(self.doc('one', self.shape()))
        script = Path(__file__).resolve().parents[1] / 'collector.py'
        completed = subprocess.run([sys.executable, '-X', 'utf8', str(script), '--database', str(self.path),
            '--storage-shapes', '--world', 'world', '--environment', 'PUBLISHED', '--shape-build', 'shape-build'],
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(completed.stdout), export_shapes(self.archive, 'world', 'PUBLISHED', 'shape-build'))
        refused = subprocess.run([sys.executable, '-X', 'utf8', str(script), '--database', str(self.path), '--storage-shapes'],
                                 capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)

    def test_standalone_collector_dependency_accepts_adjacent_public_contract(self):
        source = Path(__file__).resolve().parents[1]
        contract = source.parent / 'fixtures/resilience/storage_shape_contract.json'
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder)
            (destination / 'storage_shapes.py').write_bytes((source / 'storage_shapes.py').read_bytes())
            (destination / 'storage_shape_contract.json').write_bytes(contract.read_bytes())
            completed = subprocess.run([sys.executable, '-c',
                "from storage_shapes import capture_shape; assert not capture_shape('Resources',{'schemaVersion':4})['incomplete']"],
                cwd=destination, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
