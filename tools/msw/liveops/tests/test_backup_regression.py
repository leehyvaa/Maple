"""Synthetic online backup/restore and failure-publication checks; no host access."""
import gzip
import hashlib
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backup


class BackupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sources = self.root / 'sources'
        self.sources.mkdir()
        self.output = self.root / 'backups'
        self.output.mkdir()
        self.source = self.sources / 'liveops.sqlite'
        writer = sqlite3.connect(self.source)
        self.addCleanup(writer.close)
        self.writer = writer
        writer.execute('PRAGMA journal_mode=WAL')
        writer.execute('PRAGMA wal_autocheckpoint=0')
        writer.execute('CREATE TABLE receipts(id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
        writer.commit()
        writer.execute('INSERT INTO receipts VALUES(1,?)', ('synthetic-retained-receipt',))
        writer.commit()
        self.old = self.output / 'liveops-20260922T000000Z.sqlite.gz'
        self.old.write_bytes(b'previous-backup-must-be-preserved')

    def assert_previous_and_source_preserved(self, before_source):
        self.assertEqual(self.old.read_bytes(), b'previous-backup-must-be-preserved')
        self.assertEqual(self.source.read_bytes(), before_source)
        self.assertEqual(self.writer.execute('SELECT * FROM receipts').fetchall(),
                         [(1, 'synthetic-retained-receipt')])

    def restore(self, archive):
        restored = self.root / 'restored.sqlite'
        with gzip.open(archive, 'rb') as stream:
            restored.write_bytes(stream.read())
        with sqlite3.connect(restored) as db:
            self.assertEqual(db.execute('PRAGMA quick_check').fetchall(), [('ok',)])
            rows = db.execute('SELECT * FROM receipts').fetchall()
        # Explicitly release this test handle as well (with is not close).
        db.close()
        return rows

    def test_online_wal_receipt_restores_from_self_contained_gzip_and_keeps_all_backups(self):
        before = self.source.read_bytes()
        self.assertGreater(Path(str(self.source) + '-wal').stat().st_size, 0)
        for index in range(4):
            (self.output / f'old-{index}.sqlite.gz').write_bytes(b'preserve-' + bytes([index]))
        old_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.output.iterdir()}
        archive = backup.backup_archive(self.source, self.output)
        self.assertEqual(self.restore(archive), [(1, 'synthetic-retained-receipt')])
        self.assert_previous_and_source_preserved(before)
        self.assertEqual(old_hashes, {name: hashlib.sha256((self.output / name).read_bytes()).hexdigest()
                                     for name in old_hashes})
        self.assertEqual(set(self.output.iterdir()), {archive, *(self.output / name for name in old_hashes)})
        if os.name == 'posix':
            self.assertEqual(archive.stat().st_mode & 0o777, 0o640)

    def test_compression_starts_only_after_source_and_destination_handles_close(self):
        connections = []
        actual_connect = sqlite3.connect
        actual_compress = backup._compress

        class Connection:
            def __init__(self, *args, **kwargs):
                self.actual = actual_connect(*args, **kwargs)
                self.closed = False
                connections.append(self)

            def execute(self, *args, **kwargs):
                return self.actual.execute(*args, **kwargs)

            def backup(self, destination, *args, **kwargs):
                return self.actual.backup(destination.actual, *args, **kwargs)

            def commit(self):
                return self.actual.commit()

            def close(self):
                self.actual.close()
                self.closed = True

        def compress(snapshot, scratch):
            self.assertEqual(len(connections), 3)
            self.assertTrue(all(c.closed for c in connections))
            return actual_compress(snapshot, scratch)

        with patch.object(backup.sqlite3, 'connect', Connection), patch.object(backup, '_compress', compress):
            archive = backup.backup_archive(self.source, self.output)
        self.assertEqual(self.restore(archive), [(1, 'synthetic-retained-receipt')])

    def test_truncated_gzip_is_not_published_and_preserves_previous_backups(self):
        before = self.source.read_bytes()

        def broken_compression(_snapshot, scratch):
            scratch.write_bytes(b'\x1f\x8b\x08\x00')

        with patch.object(backup, '_compress', broken_compression):
            with self.assertRaises((EOFError, OSError)):
                backup.backup_archive(self.source, self.output)
        self.assertEqual(list(self.output.iterdir()), [self.old])
        self.assert_previous_and_source_preserved(before)

    def test_valid_gzip_with_different_content_is_not_published(self):
        def wrong_compression(_snapshot, scratch):
            scratch.write_bytes(gzip.compress(b'not-the-snapshot'))

        with patch.object(backup, '_compress', wrong_compression):
            with self.assertRaisesRegex(RuntimeError, 'BACKUP_GZIP_INTEGRITY'):
                backup.backup_archive(self.source, self.output)
        self.assertEqual(list(self.output.iterdir()), [self.old])

    def test_publication_failure_preserves_all_existing_archives_and_original(self):
        before = self.source.read_bytes()
        with patch.object(backup.os, 'link', side_effect=PermissionError('synthetic publication failure')):
            with self.assertRaises(PermissionError):
                backup.backup_archive(self.source, self.output)
        self.assertEqual(list(self.output.iterdir()), [self.old])
        self.assert_previous_and_source_preserved(before)

    def test_final_name_collision_does_not_replace_existing_backup(self):
        actual_link = os.link
        collided = []

        def collide(source, target):
            Path(target).write_bytes(b'existing-completed-backup')
            collided.append(Path(target))
            return actual_link(source, target)

        with patch.object(backup.os, 'link', collide):
            with self.assertRaises(FileExistsError):
                backup.backup_archive(self.source, self.output)
        self.assertEqual(collided[0].read_bytes(), b'existing-completed-backup')
        self.assertEqual(set(self.output.iterdir()), {self.old, collided[0]})

    def test_missing_source_is_not_created_or_reported_as_empty_backup(self):
        missing = self.sources / 'support.sqlite'
        with self.assertRaises(FileNotFoundError):
            backup.backup_archive(missing, self.output)
        self.assertFalse(missing.exists())
        self.assertEqual(list(self.output.iterdir()), [self.old])

    def test_corrupt_source_is_preserved_and_no_completed_backup_appears(self):
        corrupt = self.sources / 'support.sqlite'
        corrupt.write_bytes(b'not-sqlite-original-to-preserve')
        with self.assertRaises(sqlite3.DatabaseError):
            backup.backup_archive(corrupt, self.output)
        self.assertEqual(corrupt.read_bytes(), b'not-sqlite-original-to-preserve')
        self.assertEqual(list(self.output.iterdir()), [self.old])

    @unittest.skipUnless(os.name == 'posix' and os.geteuid() != 0,
                         'Requires unprivileged Linux/POSIX filesystem permissions')
    def test_readonly_source_directory_without_wal_sidecars_fails_then_writable_directory_recovers(self):
        # Simulate the old unit's read-only source mount. Closing the last writer
        # removes WAL/SHM, while the main header still identifies a WAL database.
        self.writer.close()
        self.source.chmod(0o440)
        self.sources.chmod(0o550)
        self.addCleanup(self.sources.chmod, 0o750)
        before = self.source.read_bytes()
        with self.assertRaises(sqlite3.OperationalError):
            backup.backup_archive(self.source, self.output)
        self.assertEqual(list(self.output.iterdir()), [self.old])
        # Candidate unit permits sidecar creation in the directory. Main DB
        # stays read-only; it is never opened immutable, replaced or checkpointed.
        self.sources.chmod(0o750)
        archive = backup.backup_archive(self.source, self.output)
        self.assertEqual(self.restore(archive), [(1, 'synthetic-retained-receipt')])
        self.assertEqual(self.source.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
