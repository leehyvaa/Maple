"""Optional, fixed-scope package export for the existing loopback collector.

This never reads MSW credentials or mutates game data. One collector process owns
the archive; package work runs serially outside HTTP request threads.
"""
import hmac
import os
import re
import secrets
import shutil
import time
from contextlib import suppress
from pathlib import Path

from analytics_contracts import ContractError, canonical
from analytics_export import _file_hash, build_package, verify_package


FILE_ID = re.compile(r'[0-9a-f]{32}')


class RemoteExports:
    def __init__(self, archive, directory, token, ingest_token, world, environment,
                 secret, profiles=('ANALYTICS',), lifetime=3600):
        if not isinstance(token, str) or len(token) < 32 or token == ingest_token:
            raise ContractError('EXPORT_TOKEN_CONFIG')
        if (not isinstance(world, str) or not 0 < len(world) <= 128
                or environment not in ('MAKER', 'PUBLISHED')
                or not profiles or not set(profiles) <= {'ANALYTICS', 'OWNER_INSPECTION'}
                or not isinstance(secret, str) or len(secret) < 32):
            raise ContractError('EXPORT_SCOPE_CONFIG')
        self.archive = archive
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.token = token
        self.world = world
        self.environment = environment
        self.scope = canonical([world, environment])
        self.secret = secret
        self.profiles = frozenset(profiles)
        self.lifetime = lifetime
        self._pending_failure = None
        # A stopped collector cannot leave a build permanently occupying a slot.
        # READY files remain downloadable across process restarts.
        with archive.connect() as db:
            db.execute("UPDATE export_jobs SET state='FAILED',error='EXPORT_INTERRUPTED' "
                       "WHERE state IN ('BUILDING','VALIDATING')")
            slots = ','.join('?' for _ in self.profiles)
            db.execute("UPDATE export_jobs SET state='FAILED',error='EXPORT_SCOPE_CHANGED' "
                       f"WHERE state='QUEUED' AND (scope<>? OR profile NOT IN ({slots}))",
                       (self.scope, *sorted(self.profiles)))

    def authorized(self, header):
        return hmac.compare_digest((header or '').encode('utf-8'),
                                   ('Bearer ' + self.token).encode('utf-8'))

    def request(self, payload):
        if (not isinstance(payload, dict) or set(payload) - {'worldId', 'environment', 'profile'}
                or payload.get('worldId') != self.world
                or payload.get('environment') != self.environment
                or payload.get('profile', 'ANALYTICS') not in self.profiles):
            raise ContractError('EXPORT_SCOPE_DENIED')
        self.expire()
        file_id = secrets.token_hex(16)
        with self.archive.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            pending = db.execute("SELECT COUNT(*) FROM export_jobs "
                                 "WHERE state IN ('QUEUED','BUILDING','VALIDATING')").fetchone()[0]
            if pending >= 2:
                raise ContractError('EXPORT_QUEUE_FULL', retryable=True)
            db.execute('''INSERT INTO export_jobs(export_id,scope,profile,state,file_id,expiry)
                          VALUES(?,?,?,'QUEUED',?,?)''',
                       (file_id, self.scope, payload.get('profile', 'ANALYTICS'), file_id,
                        time.time() + self.lifetime))
        return {'ok': True, 'exportId': file_id, 'fileId': file_id, 'state': 'QUEUED'}

    def status(self, file_id):
        self.expire()
        if not isinstance(file_id, str) or FILE_ID.fullmatch(file_id) is None:
            raise ContractError('EXPORT_FILE_ID')
        with self.archive.connect() as db:
            row = db.execute('SELECT state,bytes,hash,error,expiry,profile FROM export_jobs '
                             'WHERE file_id=? AND scope=?', (file_id, self.scope)).fetchone()
        if row is None or row[5] not in self.profiles:
            return {'ok': True, 'fileId': file_id, 'state': 'EXPIRED'}
        return {'ok': True, 'fileId': file_id, 'state': row[0], 'bytes': row[1],
                'sha256': row[2], 'code': row[3], 'expiresAt': row[4]}

    def file(self, file_id):
        status = self.status(file_id)
        if status['state'] != 'READY':
            raise ContractError('EXPORT_NOT_READY')
        path = self.directory / (file_id + '.zip')
        if not path.is_file() or path.stat().st_size != status['bytes']:
            raise ContractError('EXPORT_FILE_UNAVAILABLE')
        return path, status

    def tick(self):
        """Build at most one queued job; call from the collector's single worker."""
        self._retry_failure()
        self.expire()
        file_id = None
        try:
            with self.archive.connect() as db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute("SELECT 1 FROM export_jobs WHERE state IN ('BUILDING','VALIDATING') LIMIT 1").fetchone():
                    return 'BUSY'
                row = db.execute("SELECT file_id,profile FROM export_jobs WHERE state='QUEUED' "
                                 'AND scope=? ORDER BY rowid LIMIT 1', (self.scope,)).fetchone()
                if row is None:
                    return 'IDLE'
                file_id, profile = row
                db.execute("UPDATE export_jobs SET state='BUILDING' WHERE file_id=?", (file_id,))
        except Exception:
            if file_id is not None:
                self._pending_failure = (file_id, 'EXPORT_INTERRUPTED')
            raise
        if FILE_ID.fullmatch(file_id) is None or profile not in self.profiles:
            self._pending_failure = (file_id, 'EXPORT_SCOPE_DENIED')
            self._retry_failure()
            return 'FAILED'
        destination = self.directory / (file_id + '.zip')
        try:
            build_package(self.archive.filename, destination, profile, self.secret, self.world, self.environment)
            with self.archive.connect() as db:
                db.execute("UPDATE export_jobs SET state='VALIDATING' WHERE file_id=?", (file_id,))
            verify_package(destination)
            digest = _file_hash(destination)
            with self.archive.connect() as db:
                db.execute("UPDATE export_jobs SET state='READY',bytes=?,hash=?,error=NULL,expiry=? WHERE file_id=?",
                           (destination.stat().st_size, digest, time.time() + self.lifetime, file_id))
            return 'READY'
        except Exception:
            # Exceptions can contain local paths or private source information.
            self._pending_failure = (file_id, 'EXPORT_BUILD_FAILED')
            self._retry_failure()
            return 'FAILED'
        finally:
            self._cleanup_work(file_id)

    def _retry_failure(self):
        if self._pending_failure is None:
            return
        file_id, code = self._pending_failure
        with self.archive.connect() as db:
            # Retry only our failed build, never seize another active job or
            # downgrade a READY commit whose acknowledgement was interrupted.
            db.execute("UPDATE export_jobs SET state='FAILED',error=? WHERE file_id=? "
                       "AND state IN ('BUILDING','VALIDATING')", (code, file_id))
        # Keep the marker if the write/commit failed; a recovered DB is retried
        # before the next BUSY check. Failed copies are cleaned at expiration.
        self._pending_failure = None

    def _cleanup_work(self, file_id):
        if FILE_ID.fullmatch(file_id) is None:
            return
        work = (self.directory / (file_id + '.work')).resolve()
        # Only this service's opaque-ID staging directories can be removed.
        if work.parent == self.directory and work.is_dir():
            with suppress(OSError):
                shutil.rmtree(work)
        with suppress(OSError):
            (self.directory / (file_id + '.zip.partial')).unlink(missing_ok=True)

    def expire(self):
        with self.archive.connect() as db:
            expired = db.execute("SELECT file_id FROM export_jobs WHERE expiry<=? "
                                 "AND state IN ('QUEUED','READY','FAILED','CANCELED','EXPIRED')", (time.time(),)).fetchall()
            db.execute("UPDATE export_jobs SET state='EXPIRED' WHERE expiry<=? "
                       "AND state IN ('QUEUED','READY','FAILED','CANCELED')", (time.time(),))
        for (file_id,) in expired:
            if isinstance(file_id, str) and FILE_ID.fullmatch(file_id):
                with suppress(OSError):
                    (self.directory / (file_id + '.zip')).unlink(missing_ok=True)
                self._cleanup_work(file_id)


def configured_exports(archive, ingest_token):
    token = os.environ.get('DE_LIVEOPS_EXPORT_TOKEN', '')
    if not token:
        return None
    try:
        key_file = os.environ.get('DE_LIVEOPS_SUBJECT_KEY_FILE', '')
        secret = Path(key_file).read_text(encoding='utf-8').strip()
    except (OSError, ValueError):
        raise ContractError('EXPORT_SUBJECT_KEY_CONFIG') from None
    return RemoteExports(
        archive, os.environ.get('DE_LIVEOPS_EXPORT_DIRECTORY') or Path(archive.filename).parent / 'analytics_exports',
        token, ingest_token, os.environ.get('DE_LIVEOPS_EXPORT_WORLD_ID', ''),
        os.environ.get('DE_LIVEOPS_EXPORT_ENVIRONMENT', ''), secret,
        profiles=tuple(item.strip() for item in os.environ.get('DE_LIVEOPS_EXPORT_PROFILES', 'ANALYTICS').split(',')),
    )
