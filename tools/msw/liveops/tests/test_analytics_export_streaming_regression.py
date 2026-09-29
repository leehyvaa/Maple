"""Focused regressions for streaming collector snapshots into analytics packages."""
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analytics_export as exports
from analytics_contracts import ContractError, canonical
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

    def test_build_hashes_sqlite_without_loading_the_complete_file(self):
        original = Path.read_bytes

        def bounded_read(path):
            if path.suffix == '.sqlite':
                self.fail('Package hashing must not load an entire SQLite file')
            return original(path)

        with patch.object(Path, 'read_bytes', bounded_read):
            result = exports.build_package(
                self.source, self.root / 'bounded-build.zip', 'ANALYTICS', SECRET, 'w', 'MAKER')
        self.assertTrue(result['ok'])

    def test_verify_and_extract_read_payload_in_bounded_chunks(self):
        package = self.root / 'bounded.zip'
        exports.build_package(self.source, package, 'ANALYTICS', SECRET, 'w', 'MAKER')
        original = zipfile.ZipExtFile.read
        calls = []

        def bounded_read(member, size=-1):
            if member.name == 'data/analytics.sqlite':
                self.assertGreater(size, 0, 'Unbounded ZIP member read')
                self.assertLessEqual(size, exports.READ_CHUNK)
                calls.append(size)
            return original(member, size)

        for mode in ('verify', 'extract'):
            with self.subTest(mode=mode):
                calls.clear()
                with patch.object(exports, 'READ_CHUNK', 4096), patch.object(zipfile.ZipExtFile, 'read', bounded_read):
                    if mode == 'verify':
                        exports.verify_package(package)
                    else:
                        destination = self.root / 'bounded.sqlite'
                        exports.export_sqlite_from_package(package, destination)
                self.assertGreater(len(calls), 2)
                if mode == 'extract':
                    db = open_ready(destination)
                    try:
                        self.assertEqual(db.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0], 3)
                    finally:
                        db.close()

    def test_streamed_verification_still_checks_length_hash_and_last_chunk(self):
        package = self.root / 'intact.zip'
        exports.build_package(self.source, package, 'ANALYTICS', SECRET, 'w', 'MAKER')
        for defect in ('length', 'hash', 'last_chunk'):
            with self.subTest(defect=defect):
                broken = self.root / (defect + '.zip')
                with zipfile.ZipFile(package) as source, zipfile.ZipFile(broken, 'w') as target:
                    manifest = json.loads(source.read('manifest.json'))
                    item = next(item for item in manifest['files'] if item['path'] == 'data/analytics.sqlite')
                    if defect == 'length':
                        item['bytes'] += 1
                    elif defect == 'hash':
                        item['sha256'] = '0' * 64
                    for info in source.infolist():
                        if info.filename in ('manifest.json', 'manifest.sha256'):
                            continue
                        payload = source.read(info.filename)
                        if defect == 'last_chunk' and info.filename == 'data/analytics.sqlite':
                            payload = payload[:-1] + bytes([payload[-1] ^ 1])
                        target.writestr(info, payload)
                    body = canonical(manifest).encode('utf-8')
                    target.writestr('manifest.json', body)
                    target.writestr('manifest.sha256', hashlib.sha256(body).hexdigest())
                destination = self.root / 'previous.sqlite'
                destination.write_bytes(b'previous verified file sentinel')
                with patch.object(exports, 'READ_CHUNK', 4096):
                    with self.assertRaisesRegex(ContractError, '^FILE_HASH$'):
                        exports.export_sqlite_from_package(broken, destination)
                self.assertEqual(destination.read_bytes(), b'previous verified file sentinel')

    def test_interrupted_extraction_preserves_previous_file_and_can_retry(self):
        package = self.root / 'interrupted.zip'
        exports.build_package(self.source, package, 'ANALYTICS', SECRET, 'w', 'MAKER')
        destination = self.root / 'existing.sqlite'
        exports.export_sqlite_from_package(package, destination)
        previous = exports._file_hash(destination)
        original = zipfile.ZipExtFile.read
        members = []
        calls = {}

        def interrupted_read(member, size=-1):
            if member.name == 'data/analytics.sqlite':
                if member not in members:
                    members.append(member)
                calls[member] = calls.get(member, 0) + 1
                # The first stream verifies the package; the second extracts it.
                if len(members) == 2 and calls[member] == 2:
                    raise OSError('synthetic interrupted extraction')
            return original(member, size)

        with patch.object(exports, 'READ_CHUNK', 4096), patch.object(zipfile.ZipExtFile, 'read', interrupted_read):
            with self.assertRaisesRegex(OSError, 'synthetic interrupted extraction'):
                exports.export_sqlite_from_package(package, destination)
        self.assertEqual(exports._file_hash(destination), previous)
        exports.export_sqlite_from_package(package, destination)
        self.assertEqual(exports._file_hash(destination), previous)
        self.assertFalse(destination.with_suffix('.sqlite.partial').exists())


if __name__ == '__main__':
    unittest.main()
