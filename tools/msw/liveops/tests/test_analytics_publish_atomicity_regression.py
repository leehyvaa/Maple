"""A failed final file replacement must not remove the previous READY dataset.

All inputs and SQLite files are synthetic and temporary. The Windows case uses
an actual open SQLite handle, not a mocked publication error.
"""
import errno
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analytics_store import (
    Importer, connect, import_documents, import_json_text, import_ndjson,
    meta_map, open_ready,
)


SECRET = 'synthetic-atomic-publication-key-32'
PROFILES = ('ANALYTICS', 'OWNER_INSPECTION')


def document(subject, when):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1,
        'batchId': 'synthetic-batch', 'worldId': 'test-world',
        'environment': 'MAKER', 'producerBootId': 'test-boot',
        'events': [{
            'event_name': 'account_created', 'event_version': 1,
            'event_id': 'created', 'source_authority': 'SERVER_COMMITTED',
            'subject_ref': subject, 'occurred_at_utc_ms': when,
            'payload': {'created_at_utc_ms': when},
        }],
    }


class PublishAtomicityRegressionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='analytics-publication-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def assert_ready(self, output, package_id, when):
        db = open_ready(output)
        try:
            metadata = meta_map(db)
            self.assertEqual(metadata['completion_state'], 'READY')
            self.assertEqual(metadata['package_id'], package_id)
            self.assertEqual(
                [row[0] for row in db.execute('SELECT occurred_at_ms FROM events')],
                [when],
            )
        finally:
            db.close()

    def failed_publication(self, entrypoint):
        for profile in PROFILES:
            with self.subTest(profile=profile, entrypoint=entrypoint):
                output = self.root / (profile + '.sqlite')
                initial = import_documents(
                    output, [document('old-user', 100)], profile, SECRET)
                original = output.read_bytes()
                partial = output.with_suffix('.sqlite.partial')
                real_replace = Path.replace
                attempted = []

                def fail_replace(source, target):
                    if source == partial and Path(target) == output:
                        attempted.append(True)
                        raise PermissionError(errno.EACCES, 'synthetic publication failure')
                    return real_replace(source, target)

                replacement = document('new-user', 200)
                source = self.root / (profile + '.ndjson')
                source.write_text(json.dumps(replacement) + '\n', encoding='utf-8')
                input_bytes = source.read_bytes()
                with patch.object(Path, 'replace', fail_replace):
                    with self.assertRaises(PermissionError):
                        if entrypoint == 'documents':
                            import_documents(output, [replacement], profile, SECRET)
                        elif entrypoint == 'json':
                            import_json_text(output, json.dumps(replacement), profile, SECRET)
                        else:
                            import_ndjson(output, source, profile, SECRET)

                self.assertEqual(attempted, [True])
                self.assertTrue(partial.is_file(), 'Keep the staged dataset unpublished')
                self.assertEqual(source.read_bytes(), input_bytes)
                self.assertTrue(output.is_file(), 'Publication failure removed the previous READY dataset')
                self.assertEqual(output.read_bytes(), original)
                self.assert_ready(output, initial['package_id'], 100)

                # A normal retry rebuilds and publishes the new complete dataset.
                retried = import_documents(output, [replacement], profile, SECRET)
                self.assertNotEqual(retried['package_id'], initial['package_id'])
                self.assert_ready(output, retried['package_id'], 200)
                self.assertFalse(partial.exists())

    def test_documents_failure_preserves_previous_ready_dataset(self):
        self.failed_publication('documents')

    def test_json_failure_preserves_previous_ready_dataset(self):
        self.failed_publication('json')

    def test_ndjson_failure_preserves_previous_ready_dataset(self):
        self.failed_publication('ndjson')

    @unittest.skipUnless(os.name == 'nt', 'Windows file sharing semantics')
    def test_native_open_staging_handle_preserves_previous_ready_dataset(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                output = self.root / (profile + '.sqlite')
                initial = import_documents(
                    output, [document('old-user', 100)], profile, SECRET)
                original = output.read_bytes()
                replacement = document('new-user', 200)
                importer = Importer(output, profile, SECRET)
                db = connect(importer.partial)
                try:
                    importer.add_document(db, replacement)
                    db.commit()
                finally:
                    db.close()

                held = sqlite3.connect(importer.partial)
                try:
                    held.execute('SELECT COUNT(*) FROM metadata').fetchone()
                    with self.assertRaises(PermissionError) as raised:
                        importer.finish()
                    self.assertEqual(raised.exception.winerror, 32)
                finally:
                    held.close()

                self.assertTrue(output.is_file(), 'Windows sharing violation removed the previous READY dataset')
                self.assertEqual(output.read_bytes(), original)
                self.assert_ready(output, initial['package_id'], 100)
                retried = import_documents(output, [replacement], profile, SECRET)
                self.assert_ready(output, retried['package_id'], 200)

    def test_successful_publish_replaces_complete_dataset_for_both_profiles(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                output = self.root / (profile + '.sqlite')
                initial = import_documents(
                    output, [document('old-user', 100)], profile, SECRET)
                replaced = import_documents(
                    output, [document('new-user', 200)], profile, SECRET)
                self.assertNotEqual(replaced['package_id'], initial['package_id'])
                self.assert_ready(output, replaced['package_id'], 200)
                self.assertFalse(output.with_suffix('.sqlite.partial').exists())

    def test_failed_first_publish_does_not_expose_partial_dataset(self):
        output = self.root / 'first.sqlite'
        with patch.object(Path, 'replace', side_effect=PermissionError(
                errno.EACCES, 'synthetic publication failure')):
            with self.assertRaises(PermissionError):
                import_documents(output, [document('new-user', 200)], 'ANALYTICS', SECRET)
        self.assertFalse(output.exists())
        self.assertTrue(output.with_suffix('.sqlite.partial').is_file())


if __name__ == '__main__':
    unittest.main()
