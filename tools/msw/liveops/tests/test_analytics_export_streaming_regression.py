"""Focused regressions for streaming collector snapshots into analytics packages."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analytics_export as exports
from analytics_store import open_ready
from collector import Archive


SECRET = 'synthetic-streaming-secret-value-32chars'


class StreamingExportRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'collector.sqlite'
        self.archive = Archive(self.source)
        for index in range(3):
            self.archive.ingest({
                'kind': 'DE_ACCOUNT_JOURNAL',
                'schemaVersion': 1,
                'eventId': f'journal-{index}',
                'worldId': 'w',
                'environment': 'MAKER',
                'profileCode': f'user-{index}',
                'atUtcMs': 10 + index,
                'changes': [{'path': 'gold', 'before': index, 'after': index + 1, 'delta': 1}],
            })

    def test_build_streams_snapshot_rows_into_real_importer_and_retains_all_rows(self):
        output = self.root / 'streamed.zip'
        source_before = hashlib.sha256(self.source.read_bytes()).hexdigest()
        partial = output.with_suffix('.work') / 'data' / 'analytics.sqlite.partial'
        observed_partial = []
        original = exports._documents_from_archive

        def observed_documents(*args, **kwargs):
            for document in original(*args, **kwargs):
                observed_partial.append(partial.is_file())
                yield document

        with patch.object(exports, '_documents_from_archive', side_effect=observed_documents):
            result = exports.build_package(self.source, output, 'ANALYTICS', SECRET, 'w', 'MAKER')

        self.assertEqual(observed_partial, [True, True, True])
        self.assertTrue(result['ok'])
        self.assertEqual(exports.verify_package(output)['completion_state'], 'FINALIZED')
        extracted = self.root / 'extracted.sqlite'
        exports.export_sqlite_from_package(output, extracted)
        db = open_ready(extracted)
        try:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0], 3)
        finally:
            db.close()
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), source_before)

    def test_stream_failure_keeps_previous_verified_final_and_source_unchanged(self):
        output = self.root / 'existing.zip'
        exports.build_package(self.source, output, 'ANALYTICS', SECRET, 'w', 'MAKER')
        final_before = output.read_bytes()
        source_before = hashlib.sha256(self.source.read_bytes()).hexdigest()
        original = exports._documents_from_archive

        def interrupted_documents(*args, **kwargs):
            iterator = iter(original(*args, **kwargs))
            yield next(iterator)
            raise RuntimeError('synthetic interrupted snapshot stream')

        with patch.object(exports, '_documents_from_archive', side_effect=interrupted_documents):
            with self.assertRaisesRegex(RuntimeError, 'synthetic interrupted snapshot stream'):
                exports.build_package(self.source, output, 'ANALYTICS', SECRET, 'w', 'MAKER')

        self.assertEqual(output.read_bytes(), final_before)
        self.assertEqual(exports.verify_package(output)['completion_state'], 'FINALIZED')
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), source_before)


if __name__ == '__main__':
    unittest.main()
