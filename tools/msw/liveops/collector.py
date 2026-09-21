"""Read-only archive receiver and durable Discord notification worker (Python stdlib).

No MSW credentials or write API. Bind behind a TLS reverse proxy for published worlds.
Secrets are environment variables; response bodies and logs never echo credentials.
"""
import argparse
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def webhook_url(value):
    import re
    if not re.fullmatch(r'https://discord\.com/api(?:/v\d+)?/webhooks/\d+/[A-Za-z0-9_-]+', value):
        raise ValueError('Invalid Discord webhook URL')
    return value + '?wait=true'


class Archive:
    def __init__(self, filename):
        self.filename = str(filename)
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
              CREATE TABLE IF NOT EXISTS documents(
                id TEXT PRIMARY KEY, scope TEXT NOT NULL, kind TEXT NOT NULL,
                profile TEXT NOT NULL, scan TEXT NOT NULL, received REAL NOT NULL, body TEXT NOT NULL);
              CREATE INDEX IF NOT EXISTS scan_profiles ON documents(scope,scan,profile);
              CREATE TABLE IF NOT EXISTS alerts(
                id TEXT PRIMARY KEY, body TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'PENDING',
                attempts INTEGER NOT NULL DEFAULT 0, due REAL NOT NULL, message_id TEXT, error TEXT);
              CREATE TABLE IF NOT EXISTS archive_meta(
                archive_id TEXT PRIMARY KEY, schema_version INTEGER NOT NULL, migration_state TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS ingest_receipts(
                seq INTEGER PRIMARY KEY AUTOINCREMENT, document_id TEXT NOT NULL UNIQUE,
                canonical_hash TEXT NOT NULL, received_at REAL NOT NULL, ack_json TEXT NOT NULL,
                order_label TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS event_receipts(
                scope TEXT NOT NULL, event_id TEXT NOT NULL, payload_hash TEXT NOT NULL,
                first_document_id TEXT NOT NULL, PRIMARY KEY(scope, event_id));
              CREATE TABLE IF NOT EXISTS export_jobs(
                export_id TEXT PRIMARY KEY, scope TEXT NOT NULL, profile TEXT NOT NULL, state TEXT NOT NULL,
                file_id TEXT, bytes INTEGER, hash TEXT, error TEXT, expiry REAL);
              CREATE TABLE IF NOT EXISTS maintenance_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, detail TEXT NOT NULL, created REAL NOT NULL);
            ''')
            db.execute("INSERT OR IGNORE INTO archive_meta(archive_id,schema_version,migration_state) VALUES('local',2,'READY')")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.filename, timeout=15)
        try:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('PRAGMA synchronous=FULL')
            with db:
                yield db
        finally:
            db.close()

    def ingest(self, doc):
        if not isinstance(doc, dict) or doc.get('schemaVersion') != 1:
            raise ValueError('Invalid document')
        if doc.get('kind') == 'DE_LIVEOPS_BUNDLE':
            documents = doc.get('documents')
            if not isinstance(doc.get('bundleId'), str) or not isinstance(documents, list) or len(documents) > 25:
                raise ValueError('Invalid bundle')
            for item in documents:
                if not isinstance(item, dict) or item.get('kind') == 'DE_LIVEOPS_BUNDLE':
                    raise ValueError('Invalid nested document')
                self.ingest(item)
            return {'ok': True, 'ackId': doc['bundleId']}
        if doc.get('kind') == 'DE_ANALYTICS_BATCH':
            return self.ingest_analytics_batch(doc)
        kind = doc.get('kind')
        id_key = {'DE_ACCOUNT_EXPORT': 'exportId', 'DE_LIVEOPS_HEALTH': 'sampleId',
                  'DE_ACCOUNT_JOURNAL': 'eventId', 'DE_ACCOUNT_ACTIVITY': 'eventId',
                  'DE_ACCOUNT_EXPORT_FAILURE': 'eventId'}.get(kind)
        if not id_key or not all(isinstance(doc.get(k), str) and 0 < len(doc[k]) <= 128
                                  for k in (id_key, 'worldId', 'environment')):
            raise ValueError('Invalid identity')
        if doc['environment'] not in ('MAKER', 'PUBLISHED'):
            raise ValueError('Invalid environment')
        scope = encoded([doc['worldId'], doc['environment']])
        identity = hashlib.sha256(encoded([scope, kind, doc[id_key]]).encode()).hexdigest()
        doc = dict(doc)
        doc.pop('transportAcknowledged', None)
        body = encoded(doc)
        now = time.time()
        with self.connect() as db:
            old = db.execute('SELECT body FROM documents WHERE id=?', (identity,)).fetchone()
            if old and old[0] != body:
                raise ValueError('Identity collision')
            db.execute('INSERT OR IGNORE INTO documents VALUES(?,?,?,?,?,?,?)',
                       (identity, scope, kind, doc.get('profileCode', ''), doc.get('scanId', ''), now, body))
            if db.execute('SELECT changes()').fetchone()[0]:
                self._note_receipt(db, identity, hashlib.sha256(body.encode()).hexdigest(), now,
                                   {'ok': True, 'ackId': doc[id_key]}, 'LIVE')
            if kind == 'DE_LIVEOPS_HEALTH':
                for code, detail in self.detect(doc):
                    # Coalesce the same incident within a five-minute UTC bucket across instances.
                    bucket = int(doc.get('observedAtUtcMs', now * 1000) // 300000)
                    alert_id = hashlib.sha256(encoded([scope, bucket, code]).encode()).hexdigest()
                    notice = {'content': f"DungeonExplorers [{doc['environment']}] {code}\n{detail}\nincident={alert_id[:16]}",
                              'allowed_mentions': {'parse': []}}
                    db.execute('INSERT OR IGNORE INTO alerts(id,body,due) VALUES(?,?,?)',
                               (alert_id, encoded(notice), now))
        return {'ok': True, 'ackId': doc[id_key]}

    def _note_receipt(self, db, document_id, digest, received, ack, label):
        db.execute('''INSERT OR IGNORE INTO ingest_receipts(document_id,canonical_hash,received_at,ack_json,order_label)
                      VALUES(?,?,?,?,?)''', (document_id, digest, received, encoded(ack), label))

    def ingest_analytics_batch(self, doc):
        from analytics_contracts import ContractError, canonical, sha256_text, validate_batch
        try:
            events = validate_batch(doc)
        except ContractError as exc:
            raise ValueError(exc.code) from exc
        doc = dict(doc)
        doc.pop('transportAcknowledged', None)
        scope = encoded([doc['worldId'], doc['environment']])
        identity = hashlib.sha256(encoded([scope, 'DE_ANALYTICS_BATCH', doc['batchId']]).encode()).hexdigest()
        body = encoded(doc)
        with self.connect() as db:
            old = db.execute('SELECT body FROM documents WHERE id=?', (identity,)).fetchone()
            if old:
                if old[0] != body:
                    raise ValueError('Identity collision')
                stored = db.execute('SELECT ack_json FROM ingest_receipts WHERE document_id=?', (identity,)).fetchone()
                if stored:
                    return json.loads(stored[0])
            accepted = 0
            duplicate = 0
            fresh = []
            for event in events:
                payload_hash = sha256_text(canonical(event))
                previous = db.execute('SELECT payload_hash FROM event_receipts WHERE scope=? AND event_id=?',
                                      (scope, event['event_id'])).fetchone()
                if previous:
                    if previous[0] != payload_hash:
                        raise ValueError('EVENT_CONFLICT')
                    duplicate += 1
                else:
                    accepted += 1
                    fresh.append((event['event_id'], payload_hash))
            now = time.time()
            db.execute('INSERT OR IGNORE INTO documents VALUES(?,?,?,?,?,?,?)',
                       (identity, scope, 'DE_ANALYTICS_BATCH', '', '', now, body))
            for event_id, payload_hash in fresh:
                db.execute('''INSERT INTO event_receipts(scope,event_id,payload_hash,first_document_id)
                              VALUES(?,?,?,?)''', (scope, event_id, payload_hash, identity))
            ack = {'ok': True, 'ackId': doc['batchId'], 'acceptedEvents': accepted,
                   'duplicateEvents': duplicate, 'durability': 'LOCAL_COMMITTED'}
            if accepted + duplicate != len(events):
                raise ValueError('BATCH_COUNT')
            self._note_receipt(db, identity, hashlib.sha256(body.encode()).hexdigest(), now, ack, 'LIVE')
            db.execute('INSERT INTO maintenance_log(action,detail,created) VALUES(?,?,?)',
                       ('ANALYTICS_BATCH', encoded({'accepted': accepted, 'duplicate': duplicate}), now))
        return ack

    @staticmethod
    def detect(doc):
        totals = {}
        for group in doc.get('groups') or []:
            op = group.get('operation', 'UNKNOWN')
            totals[op] = totals.get(op, 0) + group.get('successes', 0) + group.get('failures', 0)
        for group in doc.get('groups') or []:
            failures = group.get('failures', 0)
            op, code = group.get('operation', 'UNKNOWN'), group.get('code', 'UNKNOWN')
            if failures >= 5 and failures / max(1, totals[op]) >= .2 or failures and (op == 'SAVE_BLOCKED' or code in ('SAVE_FAILED', 'ATOMIC_COMMIT_UNCERTAIN')):
                yield f'{op}:{code}', f'failures={failures}; responses={totals[op]}; inspect operations evidence'
            count = group.get('latencyCount', 0)
            if count >= 5 and group.get('latencyTotalMs', 0) / count > 3000:
                yield f'SLOW:{op}', f'meanMs={round(group["latencyTotalMs"] / count)}; samples={count}'
        loss = sum(doc.get(k, 0) for k in ('droppedGroups', 'droppedProfiles', 'economyOmitted', 'loginOmitted'))
        if loss:
            yield 'OBSERVATION_LOSS', f'omitted={loss}; diagnostic sample is incomplete'

    def checkpoint(self, world, environment, scan, profile):
        scope = encoded([world, environment])
        with self.connect() as db:
            count = db.execute('SELECT COUNT(DISTINCT profile) FROM documents WHERE scope=? AND scan=? AND kind=?',
                               (scope, scan, 'DE_ACCOUNT_EXPORT')).fetchone()[0]
            failed = db.execute('SELECT COUNT(DISTINCT profile) FROM documents WHERE scope=? AND scan=? AND kind=?',
                                (scope, scan, 'DE_ACCOUNT_EXPORT_FAILURE')).fetchone()[0]
            present = db.execute("SELECT 1 FROM documents WHERE scope=? AND scan=? AND profile=? AND kind IN ('DE_ACCOUNT_EXPORT','DE_ACCOUNT_EXPORT_FAILURE') LIMIT 1",
                                 (scope, scan, profile)).fetchone() is not None
        return {'ok': True, 'present': present, 'count': count, 'failed': failed}

    def status(self):
        with self.connect() as db:
            return {'alerts': dict(db.execute('SELECT state,COUNT(*) FROM alerts GROUP BY state')),
                    'scans': [dict(scope=json.loads(s), scanId=i, kind=k, accounts=n)
                              for s, i, k, n in db.execute("SELECT scope,scan,kind,COUNT(DISTINCT profile) FROM documents WHERE scan<>'' GROUP BY scope,scan,kind")]}

    def retry_blocked(self):
        with self.connect() as db:
            return db.execute("UPDATE alerts SET state='RETRY',due=? WHERE state='BLOCKED'", (time.time(),)).rowcount

    def export(self, destination, world=None, environment=None):
        # Streaming NDJSON keeps large archives usable without loading them into memory.
        with self.connect() as db, open(destination, 'w', encoding='utf-8', newline='\n') as out:
            query, args = 'SELECT body FROM documents', ()
            if world is not None and environment is not None:
                query += ' WHERE scope=?'
                args = (encoded([world, environment]),)
            for row in db.execute(query + ' ORDER BY received,id', args):
                out.write(row[0] + '\n')
        print('format=LEGACY_NDJSON', flush=True)

    def export_parts(self, directory, world=None, environment=None, limit=40000000):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        if any(directory.iterdir()):
            raise ValueError('Export directory must be empty')
        out, size, index = None, 0, 0
        try:
            with self.connect() as db:
                query, args = 'SELECT body FROM documents', ()
                if world is not None and environment is not None:
                    query += ' WHERE scope=?'
                    args = (encoded([world, environment]),)
                for row in db.execute(query + ' ORDER BY received,id', args):
                    raw = (row[0] + '\n').encode('utf-8')
                    if out is None or size + len(raw) > limit:
                        if out is not None:
                            out.close()
                        index += 1
                        out = open(directory / f'archive-{index:05d}.ndjson', 'xb')
                        size = 0
                    out.write(raw)
                    size += len(raw)
        finally:
            if out is not None:
                out.close()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class DiscordWorker:
    def __init__(self, archive, url, transport=None):
        self.archive = archive
        self.url = webhook_url(url) if url else None
        self.transport = transport or self.send

    def send(self, body):
        request = urllib.request.Request(self.url, data=body.encode(), headers={
            'Content-Type': 'application/json', 'User-Agent': 'DungeonExplorers-LiveOps/1.0'})
        try:
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=15) as response:
                return response.status, response.read(65536).decode(), dict(response.headers)
        except urllib.error.HTTPError as error:
            return error.code, error.read(65536).decode(), dict(error.headers)

    def tick(self, now=None):
        if not self.url:
            return 'DISABLED'
        now = time.time() if now is None else now
        # SQLite serializes competing workers. Expired IN_FLIGHT rows are eligible after a crash.
        with self.archive.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT id,body,attempts FROM alerts WHERE state IN ('PENDING','RETRY','IN_FLIGHT') AND due<=? ORDER BY due LIMIT 1", (now,)).fetchone()
            if not row:
                return 'IDLE'
            db.execute("UPDATE alerts SET state='IN_FLIGHT',attempts=attempts+1,due=? WHERE id=?", (now + 60, row[0]))
        state, error, message, due = 'RETRY', 'TRANSPORT', None, now + min(3600, 15 * 2 ** min(row[2], 8))
        try:
            status, body, headers = self.transport(row[1])
            try:
                result = json.loads(body)
            except (ValueError, TypeError):
                result = {}
            if status == 200 and isinstance(result.get('id'), str):
                state, error, message = 'SENT', '', result['id']
            elif status == 429:
                error = 'RATE_LIMITED'
                delay = float(result.get('retry_after', headers.get('Retry-After', 60)))
                due = now + max(1, min(86400, delay))
            elif status in (400, 401, 403, 404):
                state, error = 'BLOCKED', f'HTTP_{status}'
            else:
                error = f'HTTP_{status}'
        except Exception:
            pass  # Do not persist exception strings: urllib exceptions can contain the secret URL.
        with self.archive.connect() as db:
            db.execute('UPDATE alerts SET state=?,due=?,message_id=?,error=? WHERE id=?',
                       (state, due, message, error, row[0]))
        return state


def handler(archive, token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if not hmac.compare_digest(self.headers.get('Authorization', '').encode('utf-8'), ('Bearer ' + token).encode('utf-8')):
                self.reply(401, {'ok': False})
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size < 2 or size > 2100000:
                    raise ValueError('Invalid size')
                self.connection.settimeout(20)
                payload = json.loads(self.rfile.read(size))
                if self.path == '/ingest':
                    result = archive.ingest(payload)
                elif self.path == '/checkpoint':
                    result = archive.checkpoint(payload['worldId'], payload['environment'], payload['scanId'], payload['profileCode'])
                else:
                    self.reply(404, {'ok': False})
                    return
                self.reply(200, result)
            except (ValueError, KeyError, TypeError) as exc:
                code = str(exc)
                known = {'IDENTITY_COLLISION': 'Identity collision', 'EVENT_CONFLICT': 'EVENT_CONFLICT',
                         'BATCH_INVALID': 'BATCH_INVALID', 'PAYLOAD_FIELD': 'PAYLOAD_FIELD'}
                public = next((name for name, message in known.items() if code == message), 'INVALID_DOCUMENT')
                self.reply(400, {'ok': False, 'code': public, 'retryable': False})
            except Exception:
                self.reply(503, {'ok': False, 'code': 'ARCHIVE_UNAVAILABLE', 'retryable': True})

        def reply(self, status, value):
            body = encoded(value).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True)
    parser.add_argument('--export', help='Write archived documents as NDJSON and exit')
    parser.add_argument('--export-directory', help='Write bounded NDJSON parts into a new empty directory')
    parser.add_argument('--status', action='store_true', help='Show durable scan IDs and notification states')
    parser.add_argument('--retry-blocked', action='store_true', help='Retry blocked notifications after fixing the webhook')
    parser.add_argument('--world')
    parser.add_argument('--environment', choices=['MAKER', 'PUBLISHED'])
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if bool(args.world) != bool(args.environment):
        parser.error('--world and --environment must be specified together')
    archive = Archive(args.database)
    if args.status:
        print(encoded(archive.status()))
        return
    if args.retry_blocked:
        print(encoded({'retried': archive.retry_blocked()}))
        return
    if args.export_directory:
        archive.export_parts(args.export_directory, args.world, args.environment)
        return
    if args.export:
        archive.export(args.export, args.world, args.environment)
        return
    token = os.environ.get('DE_LIVEOPS_INGEST_TOKEN', '')
    if len(token) < 32:
        parser.error('DE_LIVEOPS_INGEST_TOKEN must contain at least 32 random characters')
    worker = DiscordWorker(archive, os.environ.get('DE_DISCORD_WEBHOOK_URL', ''))
    stop = threading.Event()
    def run():
        while not stop.wait(5):
            try:
                worker.tick()
            except Exception:
                print('Alert worker deferred; archive unavailable', flush=True)
    threading.Thread(target=run, daemon=True).start()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler(archive, token))
    print(f'LiveOps collector listening on loopback:{args.port}; Discord={"enabled" if worker.url else "disabled"}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == '__main__':
    main()
