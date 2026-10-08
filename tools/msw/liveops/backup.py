"""Publish verified online SQLite backups without pruning existing archives.

The source is opened mode=ro, never immutable: committed WAL pages must be read.
SQLite may need to create/access source WAL sidecars, so the service must allow
that directory access even though application writes to the source are disabled.
Python 3.11+ stdlib only. No networking or MSW write API.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import gzip
import hashlib
import os
from pathlib import Path
import re
import secrets
import sqlite3
import tempfile


CHUNK_BYTES = 1024 * 1024
DATABASES = ('liveops', 'support')


def _digest(path):
    digest = hashlib.sha256()
    size = 0
    with Path(path).open('rb') as stream:
        while chunk := stream.read(CHUNK_BYTES):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.digest()


def _snapshot(source, target):
    # Connection context managers commit/rollback; closing explicitly releases
    # handles before checking, compressing or deleting the temporary snapshot.
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True, timeout=30)) as src, \
            closing(sqlite3.connect(target, timeout=30)) as dst:
        src.execute('PRAGMA query_only=ON')
        src.backup(dst, pages=256, sleep=0.05)
        dst.commit()
        if dst.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0] != 0:
            raise RuntimeError('BACKUP_CHECKPOINT_BUSY')
        if dst.execute('PRAGMA journal_mode=DELETE').fetchone()[0].lower() != 'delete':
            raise RuntimeError('BACKUP_JOURNAL_MODE')
        if dst.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise RuntimeError('BACKUP_SQLITE_INTEGRITY')
    # Only the closed, checkpointed destination is checked without sidecars.
    with closing(sqlite3.connect(target.as_uri() + '?mode=ro&immutable=1', uri=True)) as check:
        if check.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise RuntimeError('BACKUP_SQLITE_INTEGRITY')


def _compress(snapshot, scratch):
    with snapshot.open('rb') as source, scratch.open('wb') as target:
        with gzip.GzipFile(filename='', mode='wb', fileobj=target, compresslevel=6, mtime=0) as compressed:
            while chunk := source.read(CHUNK_BYTES):
                compressed.write(chunk)
        # The gzip footer is closed before syncing and publication.
        target.flush()
        os.chmod(scratch, 0o640)
        os.fsync(target.fileno())


def _verify_gzip(snapshot, compressed):
    expected_size, expected_digest = _digest(snapshot)
    actual_size = 0
    actual_digest = hashlib.sha256()
    with gzip.open(compressed, 'rb') as stream:
        while chunk := stream.read(CHUNK_BYTES):
            actual_size += len(chunk)
            actual_digest.update(chunk)
    if (actual_size, actual_digest.digest()) != (expected_size, expected_digest):
        raise RuntimeError('BACKUP_GZIP_INTEGRITY')


def _sync_directory(directory):
    # Windows has no directory fsync through this stdlib API; Linux deployment
    # syncs the new directory entry as well as the completed compressed file.
    if os.name != 'nt':
        descriptor = os.open(directory, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def backup_archive(source, directory):
    """Create one new verified gzip, preserving originals and every older backup."""
    source = Path(source).resolve(strict=True)
    if not source.is_file() or re.fullmatch(r'[A-Za-z0-9_-]+', source.stem) is None:
        raise ValueError('BACKUP_SOURCE')
    directory = Path(directory).resolve()
    directory.mkdir(mode=0o750, parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    final = directory / f'{source.stem}-{stamp}-{secrets.token_hex(4)}.sqlite.gz'
    # Private working files are isolated from the originals. Nothing in the
    # source directory, or any existing archive, is removed or replaced.
    with tempfile.TemporaryDirectory(prefix='.backup-', dir=directory) as work:
        workspace = Path(work).resolve()
        snapshot = workspace / 'snapshot.sqlite'
        scratch = workspace / 'snapshot.sqlite.gz'
        _snapshot(source, snapshot)
        os.chmod(snapshot, 0o600)
        _compress(snapshot, scratch)
        _verify_gzip(snapshot, scratch)
        # Atomic create, never overwrite even if another invocation chose the
        # same name. Source and destination are on this directory's filesystem.
        os.link(scratch, final)
        _sync_directory(directory)
    return final


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-directory', type=Path, default=Path('/var/lib/dungeon-liveops'))
    parser.add_argument('--output-directory', type=Path)
    args = parser.parse_args(argv)
    output = args.output_directory or args.source_directory / 'backups'
    try:
        # Missing/corrupt originals are failures, never newly created databases.
        sources = [args.source_directory / f'{name}.sqlite' for name in DATABASES]
        for source in sources:
            source.resolve(strict=True)
        for source in sources:
            result = backup_archive(source, output)
            print(f'BACKUP_OK database={source.stem} file={result.name} bytes={result.stat().st_size}', flush=True)
    except (OSError, ValueError, RuntimeError, sqlite3.Error, EOFError) as error:
        # Never print stored contents, connection credentials or SQL values.
        print('BACKUP_FAILED type=' + type(error).__name__, flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
