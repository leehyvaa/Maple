"""Analytics SQLite schema, legacy import, and fact projection.

The collector database is never migrated in place. Imports read a snapshot or
export and write a new analytics file.
"""
import hashlib
import json
import sqlite3
import time
from pathlib import Path

from analytics_contracts import (
    ADAPTER_VERSION, APP_VERSION, ContractError, METRIC_VERSION, PRETTY_JSON_LIMIT,
    SCHEMA_VERSION, canonical, legacy_document_id, loads_strict, sha256_text, subject_key,
    validate_batch,
)


# Instance/operation identifiers may embed a ProfileCode. Use one namespace so
# the same reference still joins across events, journals, and account snapshots.
REFERENCE_FIELDS = {
    'event_id', 'producer_boot_id', 'connection_id', 'run_id', 'operation_id',
    'job_id', 'request_id', 'attempt_id', 'battle_id', 'settlement_id',
    'character_id', 'target_id', 'transaction_id', 'transfer_id',
}


def analytics_reference(secret, scope, value):
    if value is None or value == '':
        return value
    # Full 64-character digest also fits the catalog's character/connection IDs.
    return subject_key(secret, canonical(['reference-v1', scope]), str(value))


DDL = '''
CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE raw_records(
  id INTEGER PRIMARY KEY,
  source_ref TEXT NOT NULL UNIQUE,
  source_kind TEXT NOT NULL,
  schema_name TEXT NOT NULL,
  source_document_ref TEXT NOT NULL,
  occurrence_index INTEGER NOT NULL,
  body_json TEXT NOT NULL,
  body_hash TEXT NOT NULL,
  ingest_seq INTEGER
);
CREATE TABLE users(
  scope TEXT NOT NULL,
  subject_key TEXT NOT NULL,
  created_at_ms INTEGER,
  created_known INTEGER NOT NULL,
  first_seen_ms INTEGER,
  first_version TEXT,
  legacy INTEGER NOT NULL,
  display_label TEXT,
  PRIMARY KEY(scope, subject_key)
);
CREATE TABLE events(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  event_id TEXT NOT NULL,
  subject_key TEXT,
  event_name TEXT NOT NULL,
  event_version INTEGER NOT NULL,
  occurred_at_ms INTEGER,
  time_precision TEXT NOT NULL,
  received_at_ms INTEGER NOT NULL,
  authority TEXT NOT NULL,
  producer_boot_id TEXT,
  producer_seq INTEGER,
  connection_id TEXT,
  run_id TEXT,
  operation_id TEXT,
  build_id TEXT,
  balance_version TEXT,
  level_at_event INTEGER,
  play_mode TEXT,
  source_ref TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  UNIQUE(scope, event_id)
);
CREATE INDEX ev_subject_time ON events(scope, subject_key, occurred_at_ms, id);
CREATE INDEX ev_type_time ON events(scope, event_name, occurred_at_ms, subject_key);
CREATE INDEX ev_run ON events(scope, subject_key, run_id, occurred_at_ms, id);
CREATE INDEX ev_balance_time ON events(scope, balance_version, occurred_at_ms);
CREATE TABLE runs(
  scope TEXT NOT NULL,
  subject_key TEXT,
  run_id TEXT NOT NULL,
  started_at_ms INTEGER,
  ended_at_ms INTEGER,
  settled_at_ms INTEGER,
  mode TEXT,
  dungeon_id TEXT,
  balance_version TEXT,
  outcome TEXT,
  terminal_known INTEGER NOT NULL DEFAULT 0,
  source_ref TEXT NOT NULL,
  PRIMARY KEY(scope, run_id)
);
CREATE INDEX run_dungeon ON runs(scope, dungeon_id, balance_version, started_at_ms);
CREATE TABLE economy_transactions(
  scope TEXT NOT NULL,
  transaction_id TEXT NOT NULL,
  subject_key TEXT,
  resource_id TEXT NOT NULL,
  net INTEGER,
  opening INTEGER,
  closing INTEGER,
  coverage TEXT NOT NULL,
  occurred_at_ms INTEGER,
  source_ref TEXT NOT NULL,
  transfer_id TEXT,
  PRIMARY KEY(scope, transaction_id, resource_id)
);
CREATE INDEX econ_resource ON economy_transactions(scope, resource_id, occurred_at_ms);
CREATE INDEX econ_subject ON economy_transactions(scope, subject_key, occurred_at_ms);
CREATE TABLE economy_legs(
  scope TEXT NOT NULL,
  transaction_id TEXT NOT NULL,
  resource_id TEXT NOT NULL,
  direction TEXT NOT NULL,
  ordinal INTEGER NOT NULL,
  amount INTEGER NOT NULL,
  cause TEXT,
  transfer_id TEXT,
  other_resource TEXT,
  source_ref TEXT NOT NULL,
  PRIMARY KEY(scope, transaction_id, resource_id, direction, ordinal)
);
CREATE TABLE growth_changes(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  subject_key TEXT,
  target_id TEXT,
  kind TEXT NOT NULL,
  before_value INTEGER,
  after_value INTEGER,
  applied INTEGER,
  source_amount INTEGER,
  capped INTEGER,
  occurred_at_ms INTEGER,
  run_id TEXT,
  source_ref TEXT NOT NULL
);
CREATE TABLE activity_days(
  scope TEXT NOT NULL,
  subject_key TEXT NOT NULL,
  day_index INTEGER NOT NULL,
  timezone TEXT NOT NULL,
  activity_definition TEXT NOT NULL,
  source_ref TEXT NOT NULL,
  PRIMARY KEY(scope, subject_key, day_index, timezone, activity_definition)
);
CREATE INDEX activity_day_lookup ON activity_days(scope, timezone, activity_definition, day_index, subject_key);
CREATE TABLE activity_windows(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  subject_key TEXT,
  connection_id TEXT,
  start_ms INTEGER NOT NULL,
  end_ms INTEGER NOT NULL,
  active_ms INTEGER NOT NULL,
  watching_ms INTEGER NOT NULL,
  idle_ms INTEGER NOT NULL,
  unknown_ms INTEGER NOT NULL,
  source_ref TEXT NOT NULL
);
CREATE TABLE account_snapshots(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  subject_key TEXT,
  display_label TEXT,
  observed_at_ms INTEGER,
  scan_id TEXT,
  export_id TEXT NOT NULL,
  read_status TEXT,
  source_ref TEXT NOT NULL
);
CREATE TABLE collection_items(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  snapshot_id INTEGER NOT NULL,
  subject_key TEXT,
  item_kind TEXT NOT NULL,
  item_id TEXT NOT NULL,
  sort_value INTEGER,
  label TEXT,
  source_ref TEXT NOT NULL
);
CREATE INDEX collection_sort ON collection_items(scope, item_kind, sort_value, id);
CREATE TABLE metric_windows(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  producer TEXT,
  generation INTEGER,
  observed_at_ms INTEGER,
  cumulative INTEGER,
  successes INTEGER,
  failures INTEGER,
  unknown_count INTEGER,
  latency_bucket INTEGER,
  latency_count INTEGER,
  source_ref TEXT NOT NULL
);
CREATE TABLE quality_intervals(
  id INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  channel TEXT NOT NULL,
  reason TEXT NOT NULL,
  count INTEGER NOT NULL,
  note TEXT
);
'''


def connect(path):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db


def create_database(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + '.partial')
    if partial.exists():
        partial.unlink()
    db = connect(partial)
    try:
        db.executescript(DDL)
        _meta(db, {
            'schema_version': SCHEMA_VERSION,
            'adapter_version': ADAPTER_VERSION,
            'metric_version': METRIC_VERSION,
            'app_version': APP_VERSION,
            'completion_state': 'BUILDING',
            'package_id': '',
        })
        db.commit()
    finally:
        db.close()
    return partial


def _meta(db, values):
    db.executemany('INSERT INTO metadata(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                   [(key, str(value)) for key, value in values.items()])


def meta_map(db):
    return {row['key']: row['value'] for row in db.execute('SELECT key,value FROM metadata')}


def mark_ready(db, package_id, as_of):
    fingerprint = logical_fingerprint(db)
    if package_id is None:
        metadata = meta_map(db)
        # Final facts and analysis context identify a dataset; its filename and
        # import counts do not. Keep wall-clock publication time out of the ID.
        context = [metadata.get(key, '') for key in (
            'schema_version', 'adapter_version', 'metric_version',
            'profile', 'identity_policy_version')]
        package_id = sha256_text(canonical([
            'ANALYTICS_DATASET_V1', fingerprint, context,
            as_of if as_of is not None else '',
        ]))[:32]
    _meta(db, {
        'completion_state': 'READY',
        'package_id': package_id,
        'analysis_as_of_utc_ms': as_of if as_of is not None else '',
        'logical_fingerprint': fingerprint,
        'finalized_at_ms': int(time.time() * 1000),
    })
    return package_id


def logical_fingerprint(db):
    digest = hashlib.sha256()
    for table in ('raw_records', 'users', 'events', 'runs', 'economy_transactions', 'economy_legs',
                  'growth_changes', 'activity_days', 'activity_windows', 'account_snapshots',
                  'collection_items', 'metric_windows', 'quality_intervals'):
        columns = [row[1] for row in db.execute(f'PRAGMA table_info({table})') if row[1] != 'id']
        query = f'SELECT {",".join(columns)} FROM {table} ORDER BY {",".join(columns)}'
        for record in db.execute(query):
            digest.update(canonical(list(record)).encode('utf-8'))
            digest.update(b'\n')
    return digest.hexdigest()


def open_ready(path, readonly=True):
    uri = Path(path).resolve().as_uri()
    if readonly:
        db = sqlite3.connect(f'{uri}?mode=ro', uri=True, timeout=30)
    else:
        db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA query_only=ON' if readonly else 'PRAGMA query_only=OFF')
        db.execute('PRAGMA trusted_schema=OFF')
    except sqlite3.Error as exc:
        db.close()
        raise ContractError('SQLITE_OPEN') from exc
    state = meta_map(db)
    if state.get('completion_state') != 'READY':
        db.close()
        raise ContractError('DATASET_NOT_READY')
    _assert_plain_schema(db)
    return db


def _assert_plain_schema(db):
    allowed = {
        'metadata', 'raw_records', 'users', 'events', 'runs', 'economy_transactions', 'economy_legs',
        'growth_changes', 'activity_days', 'activity_windows', 'account_snapshots', 'collection_items',
        'metric_windows', 'quality_intervals',
    }
    for name, kind in db.execute("SELECT name,type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"):
        if kind == 'index':
            continue
        if kind != 'table' or name not in allowed:
            raise ContractError('SCHEMA_REJECTED')


class Importer:
    def __init__(self, path, profile, secret, world=None, environment=None, cancel=None):
        if profile not in ('ANALYTICS', 'OWNER_INSPECTION'):
            raise ContractError('PROFILE')
        self.profile = profile
        self.secret = secret
        self.world = world
        self.environment = environment
        self.cancel = cancel
        self.partial = create_database(path)
        self.output = Path(path)
        self.counts = {'accepted': 0, 'duplicate': 0, 'conflict': 0, 'excluded': 0, 'unsupported': 0}
        self.as_of = None

    def _check_cancel(self):
        if self.cancel is not None and self.cancel.is_set():
            raise ContractError('CANCELLED')

    def add_raw(self, db, source_ref, kind, body, seq=None):
        encoded = self._stored_raw_body(body)
        db.execute('''INSERT INTO raw_records(source_ref,source_kind,schema_name,source_document_ref,occurrence_index,body_json,body_hash,ingest_seq)
                      VALUES(?,?,?,?,0,?,?,?)''',
                   (source_ref, kind, 'v1', source_ref, encoded, sha256_text(encoded), seq))

    def _stored_raw_body(self, body):
        if self.profile == 'ANALYTICS':
            # Do not write private input first and redact it later: SQLite free
            # pages/journals could otherwise retain the original save payload.
            body = self._analytics_raw(body)
        return canonical(body) if not isinstance(body, str) else body

    def _registered_event_producer(self, db, source_ref, fallback):
        if not isinstance(source_ref, str):
            return fallback
        document_ref, separator, index_text = source_ref.rpartition(':')
        if not separator or not index_text.isdigit():
            return fallback
        raw = db.execute('SELECT body_json FROM raw_records WHERE source_ref=?', (document_ref,)).fetchone()
        if raw is None:
            return fallback
        try:
            document = json.loads(raw['body_json'])
            events = document.get('events') if isinstance(document, dict) else None
            index = int(index_text)
            item = events[index] if isinstance(events, list) and 0 <= index < len(events) else None
        except (ValueError, TypeError, IndexError):
            return fallback
        return item.get('producer_boot_id') if isinstance(item, dict) else fallback

    def subject(self, scope, profile_code, legacy):
        if not profile_code:
            return None
        if self.profile == 'OWNER_INSPECTION':
            return 'owner:' + sha256_text(canonical([scope, profile_code]))[:32], profile_code
        return subject_key(self.secret, scope, profile_code), ''

    def reference(self, scope, value):
        if self.profile == 'OWNER_INSPECTION':
            return value
        return analytics_reference(self.secret, scope, value)

    def _analytics_event(self, scope, event):
        # validate_batch has already restricted the envelope and payload to the
        # event catalog. Never mutate the collector's input objects.
        safe = dict(event)
        safe['payload'] = {
            key: self.reference(scope, value) if key in REFERENCE_FIELDS else value
            for key, value in event['payload'].items()
        }
        for key in REFERENCE_FIELDS:
            if key in safe:
                safe[key] = self.reference(scope, safe[key])
        profile = event.get('subject_ref')
        if profile:
            safe['subject_ref'] = subject_key(self.secret, scope, profile)
        return safe

    def _analytics_raw(self, doc):
        scope = canonical([doc['worldId'], doc['environment']])
        kind = doc['kind']
        safe = {key: doc[key] for key in ('kind', 'schemaVersion', 'worldId', 'environment')}
        if doc.get('profileCode'):
            safe['subject_key'] = subject_key(self.secret, scope, doc['profileCode'])
        for key in ('batchId', 'producerBootId', 'eventId', 'exportId', 'scanId', 'sampleId'):
            if key in doc:
                safe[key] = self.reference(scope, doc[key])
        # Legacy raw documents have not passed the new event catalog. Construct
        # a per-kind allowlist instead of recursively copying arbitrary JSON.
        fields = {
            'DE_ANALYTICS_BATCH': (),
            'DE_ACCOUNT_JOURNAL': ('atUtcMs', 'reason', 'status', 'coverage'),
            'DE_ACCOUNT_ACTIVITY': ('atUtcMs', 'dayUtc', 'createdAtUtcMs'),
            'DE_ACCOUNT_EXPORT': ('observedAtUtcMs', 'complete'),
            'DE_ACCOUNT_EXPORT_FAILURE': ('observedAtUtcMs', 'code'),
            'DE_LIVEOPS_HEALTH': ('observedAtUtcMs', 'droppedGroups', 'droppedProfiles', 'economyOmitted', 'loginOmitted', 'omittedStorageBuckets'),
        }[kind]
        for key in fields:
            if key in doc and isinstance(doc[key], (str, int, bool)):
                safe[key] = doc[key]
        if kind == 'DE_ANALYTICS_BATCH':
            safe['events'] = [self._analytics_event(scope, item) for item in doc['events']]
        elif kind == 'DE_ACCOUNT_JOURNAL':
            changes = doc.get('changes') or []
            rows = changes.values() if isinstance(changes, dict) else changes
            safe['changes'] = [
                {key: row[key] for key in ('path', 'before', 'after', 'delta')
                 if key in row and isinstance(row[key], (str, int))}
                for row in rows if isinstance(row, dict)
            ]
        elif kind == 'DE_ACCOUNT_EXPORT':
            # Projections use domains that must not enter the analytics raw JSON.
            # Retain only a keyed fingerprint so changed character/equipment/run
            # facts under the same export ID cannot be accepted as an exact retry.
            safe['source_content_hmac'] = subject_key(
                self.secret, canonical(['document-content-v1', scope]), canonical(doc))
        elif kind == 'DE_LIVEOPS_HEALTH':
            safe['groups'] = [
                {key: row[key] for key in ('operation', 'code', 'successes', 'failures', 'latencyCount', 'latencyTotalMs')
                 if key in row and isinstance(row[key], (str, int))}
                for row in (doc.get('groups') or []) if isinstance(row, dict)
            ]
            storage = doc.get('storage') or {}
            if isinstance(storage, dict):
                safe['storage'] = {
                    'generation': storage.get('generation') if isinstance(storage.get('generation'), int) else None,
                    'instanceToken': storage.get('instanceToken') if type(storage.get('instanceToken')) is int else None,
                    'instanceTokenKnown': storage.get('instanceTokenKnown') is True,
                    'droppedPageObservations': storage.get('droppedPageObservations') if type(storage.get('droppedPageObservations')) is int else None,
                    'buckets': [{key: row[key] for key in ('attempts', 'methodName', 'group')
                                 if key in row and isinstance(row[key], (int, str))}
                                for row in (storage.get('buckets') or []) if isinstance(row, dict)],
                }
        # Account domains are deliberately not raw-exported in ANALYTICS.
        # The existing typed projections retain their numeric collection facts.
        return safe

    def ensure_user(self, db, scope, subject, created_at, known, seen, version, legacy, label):
        if subject is None:
            return
        row = db.execute('SELECT created_at_ms,created_known FROM users WHERE scope=? AND subject_key=?', (scope, subject)).fetchone()
        if row is None:
            db.execute('''INSERT INTO users(scope,subject_key,created_at_ms,created_known,first_seen_ms,first_version,legacy,display_label)
                          VALUES(?,?,?,?,?,?,?,?)''', (scope, subject, created_at, 1 if known else 0, seen, version or '', 1 if legacy else 0, label or ''))
            return
        if known and not row['created_known']:
            db.execute('UPDATE users SET created_at_ms=?,created_known=1 WHERE scope=? AND subject_key=?', (created_at, scope, subject))

    def add_event(self, db, event):
        payload = event.get('payload') or {}
        scope = event['scope']
        semantic = {
            'subject_key': event.get('subject_key'),
            'event_name': event['event_name'],
            'event_version': event.get('event_version', 1),
            'occurred_at_ms': event.get('occurred_at_ms'),
            'time_precision': event.get('time_precision', 'EXACT' if event.get('occurred_at_ms') is not None else 'UNKNOWN'),
            'authority': event.get('authority', 'SERVER_OBSERVED'),
            'producer_boot_id': event.get('producer_boot_id'),
            'producer_seq': event.get('producer_seq'),
            'connection_id': event.get('connection_id'),
            'run_id': event.get('run_id') or payload.get('run_id'),
            'operation_id': event.get('operation_id'),
            'build_id': event.get('build_id'),
            'balance_version': event.get('balance_version') or payload.get('balance_version'),
            'level_at_event': event.get('level_at_event'),
            'play_mode': event.get('play_mode'),
            'payload_json': canonical(payload),
        }
        identity_semantic = dict(semantic)
        identity_semantic['producer_boot_id'] = event.get('registered_producer_boot_id')
        try:
            db.execute('''INSERT INTO events(scope,event_id,subject_key,event_name,event_version,occurred_at_ms,time_precision,received_at_ms,authority,producer_boot_id,producer_seq,connection_id,run_id,operation_id,build_id,balance_version,level_at_event,play_mode,source_ref,payload_json)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
                scope, event['event_id'], semantic['subject_key'], semantic['event_name'], semantic['event_version'],
                semantic['occurred_at_ms'], semantic['time_precision'], event.get('received_at_ms', 0), semantic['authority'],
                semantic['producer_boot_id'], semantic['producer_seq'], semantic['connection_id'], semantic['run_id'],
                semantic['operation_id'], semantic['build_id'], semantic['balance_version'], semantic['level_at_event'],
                semantic['play_mode'], event['source_ref'], semantic['payload_json']))
        except sqlite3.IntegrityError:
            columns = ','.join(semantic)
            old = db.execute(f'SELECT {columns},source_ref FROM events WHERE scope=? AND event_id=?',
                             (scope, event['event_id'])).fetchone()
            if old:
                old_semantic = {key: old[key] for key in semantic}
                old_semantic['producer_boot_id'] = self._registered_event_producer(
                    db, old['source_ref'], old['producer_boot_id'])
            else:
                old_semantic = None
            if old_semantic and all(old_semantic[key] == value for key, value in identity_semantic.items()):
                self.counts['duplicate'] += 1
                return False
            raise ContractError('EVENT_CONFLICT')
        self._project(db, event)
        self.counts['accepted'] += 1
        return True

    def _project(self, db, event):
        name = event['event_name']
        payload = event.get('payload') or {}
        scope = event['scope']
        subject = event.get('subject_key')
        when = event.get('occurred_at_ms')
        if name == 'account_created' and subject:
            self.ensure_user(db, scope, subject, payload.get('created_at_utc_ms', when), True, when, event.get('balance_version'), False, event.get('display_label'))
        elif subject:
            self.ensure_user(db, scope, subject, None, False, when, event.get('balance_version'), event.get('authority') == 'LEGACY_IMPORT', event.get('display_label'))
        if name == 'expedition_entry_result' and payload.get('outcome') == 'STARTED' and payload.get('run_id'):
            db.execute('''INSERT INTO runs(scope,subject_key,run_id,started_at_ms,mode,dungeon_id,balance_version,outcome,terminal_known,source_ref)
                          VALUES(?,?,?,?,?,?,?,'STARTED',0,?)
                          ON CONFLICT(scope,run_id) DO UPDATE SET
                          subject_key=COALESCE(runs.subject_key,excluded.subject_key),
                          started_at_ms=COALESCE(runs.started_at_ms,excluded.started_at_ms),
                          mode=CASE WHEN runs.mode='LEGACY_RUN_HISTORY' THEN excluded.mode ELSE COALESCE(runs.mode,excluded.mode) END,
                          dungeon_id=COALESCE(runs.dungeon_id,excluded.dungeon_id),
                          balance_version=COALESCE(runs.balance_version,excluded.balance_version)''',
                       (scope, subject, payload['run_id'], when, payload.get('mode'), payload.get('dungeon_id'), event.get('balance_version'), event['source_ref']))
        if name == 'expedition_terminal' and payload.get('run_id'):
            # A later UNKNOWN observation cannot erase a classified result.
            # Known terminal results still take precedence over settlement.
            db.execute('''INSERT INTO runs(scope,subject_key,run_id,ended_at_ms,outcome,terminal_known,source_ref)
                          VALUES(?,?,?,?,?,1,?)
                          ON CONFLICT(scope,run_id) DO UPDATE SET ended_at_ms=excluded.ended_at_ms,
                          outcome=CASE WHEN excluded.outcome='UNKNOWN' AND
                          runs.outcome IN ('SUCCESS','DEFEAT','ESCAPE','CANCEL')
                          THEN runs.outcome ELSE excluded.outcome END,
                          terminal_known=1''',
                       (scope, subject, payload['run_id'], when, payload.get('outcome'), event['source_ref']))
        if name == 'settlement_committed' and payload.get('run_id'):
            # A native history cause (or UNKNOWN) is not yet a registered
            # terminal category. Refine it from a known event, but preserve an
            # already classified terminal result and never downgrade to UNKNOWN.
            db.execute('''INSERT INTO runs(scope,subject_key,run_id,settled_at_ms,outcome,terminal_known,source_ref)
                          VALUES(?,?,?,?,?,1,?)
                          ON CONFLICT(scope,run_id) DO UPDATE SET settled_at_ms=excluded.settled_at_ms,
                          outcome=CASE WHEN runs.terminal_known=1 AND
                          (runs.outcome IN ('SUCCESS','DEFEAT','ESCAPE','CANCEL') OR
                           excluded.outcome NOT IN ('SUCCESS','DEFEAT','ESCAPE','CANCEL'))
                          THEN runs.outcome ELSE excluded.outcome END,
                          terminal_known=1''',
                       (scope, subject, payload['run_id'], when, payload.get('outcome') or 'SUCCESS', event['source_ref']))
        if name == 'economy_detail_committed' and payload.get('coverage') == 'GROSS':
            self._gross(db, event)
        if name == 'character_xp_committed':
            db.execute('''INSERT INTO growth_changes(scope,subject_key,target_id,kind,before_value,after_value,applied,source_amount,capped,occurred_at_ms,run_id,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                       (scope, subject, payload.get('character_id'), 'CHARACTER_XP', payload.get('level_before'), payload.get('level_after'),
                        payload.get('applied_xp'), payload.get('source_xp'), (payload.get('source_xp') or 0) - (payload.get('applied_xp') or 0),
                        when, payload.get('run_id') or event.get('run_id'), event['source_ref']))
        if name == 'expedition_progress_committed':
            db.execute('''INSERT INTO growth_changes(scope,subject_key,target_id,kind,before_value,after_value,applied,source_amount,capped,occurred_at_ms,run_id,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                       (scope, subject, 'expedition', 'EXPEDITION_LEVEL', payload.get('level_before'), payload.get('level_after'),
                        payload.get('levelup_count'), None, None, when,
                        payload.get('run_id') or event.get('run_id'), event['source_ref']))
        if name == 'activity_window':
            db.execute('''INSERT INTO activity_windows(scope,subject_key,connection_id,start_ms,end_ms,active_ms,watching_ms,idle_ms,unknown_ms,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?)''',
                       (scope, subject, event.get('connection_id'), payload['start_ms'], payload['end_ms'], payload['active_ms'],
                        payload['watching_ms'], payload['idle_ms'], payload['unknown_ms'], event['source_ref']))
        if name in ('account_created', 'expedition_entry_result', 'settlement_committed', 'command_observed', 'growth_action_result') and when is not None and subject:
            from analytics_contracts import kst_day_index
            db.execute('''INSERT OR IGNORE INTO activity_days(scope,subject_key,day_index,timezone,activity_definition,source_ref)
                          VALUES(?,?,?,?,?,?)''', (scope, subject, kst_day_index(when), 'KST', 'GAMEPLAY', event['source_ref']))

    def _gross(self, db, event):
        payload = event['payload']
        scope = event['scope']
        direction = payload['direction']
        amount = payload['amount']
        signed = amount if direction == 'IN' else -amount if direction == 'OUT' else 0
        # A linked journal already supplies the authoritative net. Gross legs
        # explain that transaction; even later legs must not add its net again.
        db.execute('''INSERT INTO economy_transactions(scope,transaction_id,subject_key,resource_id,net,opening,closing,coverage,occurred_at_ms,source_ref,transfer_id)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(scope,transaction_id,resource_id) DO UPDATE SET
                      net=CASE WHEN EXISTS (
                          SELECT 1 FROM raw_records r
                          WHERE r.source_ref=economy_transactions.source_ref
                          AND r.source_kind='DE_ACCOUNT_JOURNAL'
                      ) THEN economy_transactions.net
                      ELSE COALESCE(economy_transactions.net,0)+excluded.net END,
                      opening=COALESCE(economy_transactions.opening,excluded.opening),
                      closing=COALESCE(economy_transactions.closing,excluded.closing),
                      coverage='GROSS' ''',
                   (scope, payload['transaction_id'], event.get('subject_key'), payload['resource_id'], signed,
                    payload.get('opening'), payload.get('closing'), 'GROSS', event.get('occurred_at_ms'), event['source_ref'], payload.get('transfer_id')))
        ordinal = db.execute('SELECT COUNT(*) FROM economy_legs WHERE scope=? AND transaction_id=? AND resource_id=?',
                             (scope, payload['transaction_id'], payload['resource_id'])).fetchone()[0]
        db.execute('''INSERT INTO economy_legs(scope,transaction_id,resource_id,direction,ordinal,amount,cause,transfer_id,other_resource,source_ref)
                      VALUES(?,?,?,?,?,?,?,?,?,?)''',
                   (scope, payload['transaction_id'], payload['resource_id'], direction, ordinal, amount, payload.get('cause'),
                    payload.get('transfer_id'), payload.get('other_resource'), event['source_ref']))

    def add_document(self, db, doc, seq=None):
        self._check_cancel()
        if not isinstance(doc, dict) or doc.get('schemaVersion') != 1:
            self.counts['unsupported'] += 1
            db.execute('INSERT INTO quality_intervals(scope,channel,reason,count,note) VALUES(?,?,?,?,?)',
                       ('', 'import', 'UNSUPPORTED_SCHEMA', 1, 'schema'))
            return
        kind = doc.get('kind')
        if kind == 'DE_LIVEOPS_BUNDLE':
            for index, item in enumerate(doc.get('documents') or []):
                if not isinstance(item, dict):
                    self.counts['excluded'] += 1
                    continue
                self.add_document(db, item, seq)
            return
        if ((self.world and doc.get('worldId') != self.world)
                or (self.environment and doc.get('environment') != self.environment)):
            self.counts['excluded'] += 1
            return
        try:
            scope, identity = legacy_document_id(doc)
        except ContractError:
            self.counts['unsupported'] += 1
            return
        identity = self.reference(scope, identity)
        known = {'DE_ANALYTICS_BATCH', 'DE_ACCOUNT_JOURNAL', 'DE_ACCOUNT_ACTIVITY', 'DE_ACCOUNT_EXPORT',
                 'DE_ACCOUNT_EXPORT_FAILURE', 'DE_LIVEOPS_HEALTH'}
        if kind not in known:
            self.counts['unsupported'] += 1
            db.execute('INSERT INTO quality_intervals(scope,channel,reason,count,note) VALUES(?,?,?,?,?)',
                       (scope, 'import', 'UNSUPPORTED_KIND', 1, ''))
            return
        if kind == 'DE_ANALYTICS_BATCH':
            validate_batch(doc)
        old = db.execute('SELECT body_json,body_hash FROM raw_records WHERE source_ref=?', (identity,)).fetchone()
        if old:
            stored_body = self._stored_raw_body(doc)
            digest = sha256_text(stored_body)
            if old['body_hash'] == digest and old['body_json'] == stored_body:
                self.counts['duplicate'] += 1
                return
            self.counts['conflict'] += 1
            raise ContractError('DOCUMENT_CONFLICT')
        self.add_raw(db, identity, kind, doc, seq)
        if kind == 'DE_ANALYTICS_BATCH':
            for index, event in enumerate(doc['events']):
                self._from_batch_event(db, doc, event, f'{identity}:{index}')
        elif kind == 'DE_ACCOUNT_JOURNAL':
            self._journal(db, doc, scope, identity)
        elif kind == 'DE_ACCOUNT_ACTIVITY':
            self._activity(db, doc, scope, identity)
        elif kind == 'DE_ACCOUNT_EXPORT':
            self._export(db, doc, scope, identity)
        elif kind == 'DE_ACCOUNT_EXPORT_FAILURE':
            db.execute('INSERT INTO quality_intervals(scope,channel,reason,count,note) VALUES(?,?,?,?,?)',
                       (scope, 'account_export', 'EXPLICIT_FAILURE', 1, doc.get('code') or ''))
        elif kind == 'DE_LIVEOPS_HEALTH':
            self._health(db, doc, scope, identity)
        if kind != 'DE_ANALYTICS_BATCH':
            self.counts['accepted'] += 1

    def _from_batch_event(self, db, doc, event, source_ref):
        scope = canonical([doc['worldId'], doc['environment']])
        profile = event.get('subject_ref') or ''
        subject, label = self.subject(scope, profile, False) if profile else (None, '')
        if self.profile == 'ANALYTICS':
            event = self._analytics_event(scope, event)
        registered_producer_boot_id = event.get('producer_boot_id')
        when = event.get('occurred_at_utc_ms')
        if when is not None and (self.as_of is None or when > self.as_of):
            self.as_of = when
        payload = event.get('payload') or {}
        self.add_event(db, {
            'scope': scope, 'event_id': event['event_id'], 'subject_key': subject, 'display_label': label,
            'event_name': event['event_name'], 'event_version': event['event_version'], 'occurred_at_ms': when,
            'received_at_ms': when or 0, 'authority': event['source_authority'],
            # Preserve the registered envelope after profile conversion; using
            # only payload loses growth/run and activity/connection joins.
            'producer_boot_id': event.get('producer_boot_id') or self.reference(scope, doc.get('producerBootId')),
            'registered_producer_boot_id': registered_producer_boot_id,
            'producer_seq': event.get('producer_seq'),
            'connection_id': event.get('connection_id') or payload.get('connection_id'),
            'run_id': payload.get('run_id') or event.get('run_id'),
            'operation_id': event.get('operation_id'), 'build_id': event.get('build_id'),
            'level_at_event': event.get('level_at_event'), 'play_mode': event.get('play_mode'),
            'balance_version': event.get('balance_version'), 'source_ref': source_ref, 'payload': payload,
        })

    def _journal(self, db, doc, scope, identity):
        profile = doc.get('profileCode') or ''
        subject, label = self.subject(scope, profile, True)
        when = doc.get('atUtcMs') if isinstance(doc.get('atUtcMs'), int) else None
        changes = doc.get('changes') or []
        if isinstance(changes, dict):
            changes = list(changes.values())
        for change in changes:
            if not isinstance(change, dict) or isinstance(change.get('delta'), bool) or not isinstance(change.get('delta'), int):
                continue
            path = change.get('path') or 'UNKNOWN'
            # Gross details may arrive first. Preserve their legs/coverage, but
            # use this exact journal identity for net and known balance values.
            db.execute('''INSERT INTO economy_transactions(scope,transaction_id,subject_key,resource_id,net,opening,closing,coverage,occurred_at_ms,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?)
                          ON CONFLICT(scope,transaction_id,resource_id) DO UPDATE SET
                          net=excluded.net,
                          opening=COALESCE(excluded.opening,economy_transactions.opening),
                          closing=COALESCE(excluded.closing,economy_transactions.closing),
                          source_ref=excluded.source_ref''',
                       (scope, self.reference(scope, doc.get('eventId')), subject, path, change['delta'], change.get('before') if isinstance(change.get('before'), int) else None,
                        change.get('after') if isinstance(change.get('after'), int) else None, 'NET_ONLY', when, identity))
        self.ensure_user(db, scope, subject, None, False, when, None, True, label)

    def _activity(self, db, doc, scope, identity):
        profile = doc.get('profileCode') or ''
        subject, label = self.subject(scope, profile, True)
        day = doc.get('dayUtc')
        if isinstance(day, int) and day >= 0:
            db.execute('''INSERT OR IGNORE INTO activity_days(scope,subject_key,day_index,timezone,activity_definition,source_ref)
                          VALUES(?,?,?,?,?,?)''', (scope, subject, day, 'UTC', 'LEGACY_UTC_ACTIVE_DAY', identity))
        created = doc.get('createdAtUtcMs') if isinstance(doc.get('createdAtUtcMs'), int) and doc.get('createdAtUtcMs', 0) > 0 else None
        self.ensure_user(db, scope, subject, created, created is not None, None, None, True, label)

    def _export(self, db, doc, scope, identity):
        profile = doc.get('profileCode') or ''
        subject, label = self.subject(scope, profile, True)
        when = doc.get('observedAtUtcMs') if isinstance(doc.get('observedAtUtcMs'), int) else None
        self.ensure_user(db, scope, subject, None, False, when, None, True, label)
        cursor = db.execute('''INSERT INTO account_snapshots(scope,subject_key,display_label,observed_at_ms,scan_id,export_id,read_status,source_ref)
                               VALUES(?,?,?,?,?,?,?,?)''',
                            (scope, subject, label if self.profile == 'OWNER_INSPECTION' else '', when, self.reference(scope, doc.get('scanId') or ''),
                             self.reference(scope, doc.get('exportId')) or identity, 'READABLE' if doc.get('complete') else 'PARTIAL', identity))
        snapshot_id = cursor.lastrowid
        domains = doc.get('domains') or {}
        characters = ((domains.get('Characters') or {}).get('data') or {}).get('characters') or {}
        if isinstance(characters, dict):
            rows = characters.values()
        elif isinstance(characters, list):
            rows = characters
        else:
            rows = []
        for item in rows:
            if not isinstance(item, dict):
                continue
            level = item.get('level') if isinstance(item.get('level'), int) else None
            db.execute('''INSERT INTO collection_items(scope,snapshot_id,subject_key,item_kind,item_id,sort_value,label,source_ref)
                          VALUES(?,?,?,?,?,?,?,?)''',
                       (scope, snapshot_id, subject, 'character', self.reference(scope, str(item.get('characterId') or item.get('id') or '')), level, '', identity))
        items = ((domains.get('Inventory') or {}).get('data') or {}).get('items') or {}
        sequence = items.values() if isinstance(items, dict) else items if isinstance(items, list) else []
        for item in sequence:
            if not isinstance(item, dict):
                continue
            # BuildInventoryItem's persisted names come first; keep older export
            # aliases readable, without substituting a guessed numeric value.
            power = next((item[key] for key in ('powerScore', 'power', 'equipmentLevel', 'level')
                          if isinstance(item.get(key), int)), None)
            db.execute('''INSERT INTO collection_items(scope,snapshot_id,subject_key,item_kind,item_id,sort_value,label,source_ref)
                          VALUES(?,?,?,?,?,?,?,?)''',
                       (scope, snapshot_id, subject, 'equipment', self.reference(scope, str(item.get('itemInstanceId') or item.get('itemId') or item.get('id') or '')), power, '', identity))
        history = ((domains.get('RunHistory') or {}).get('data') or {}).get('entries') or {}
        entries = history.values() if isinstance(history, dict) else []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            # Native history stores a distinct receipt ID as well as the run ID.
            # Events join by run_id; a receipt must not create a second run.
            run_id = str(entry.get('runId') or entry.get('settlementId') or '')
            if not run_id:
                continue
            outcome = entry.get('settlementOutcome') or ('SUCCESS' if entry.get('winner') == 'PARTY' else 'UNKNOWN')
            db.execute('''INSERT INTO runs(scope,subject_key,run_id,dungeon_id,balance_version,outcome,terminal_known,source_ref,mode)
                          VALUES(?,?,?,?,?,?,1,?,'LEGACY_RUN_HISTORY')
                          ON CONFLICT(scope,run_id) DO UPDATE SET
                          subject_key=COALESCE(runs.subject_key,excluded.subject_key),
                          dungeon_id=COALESCE(runs.dungeon_id,excluded.dungeon_id),
                          balance_version=COALESCE(runs.balance_version,excluded.balance_version),
                          outcome=CASE WHEN runs.terminal_known=1 THEN runs.outcome ELSE excluded.outcome END,
                          terminal_known=1''',
                       (scope, subject, self.reference(scope, run_id), entry.get('dungeonId'), entry.get('balanceVersion'), outcome, identity))

    def _health(self, db, doc, scope, identity):
        for group in doc.get('groups') or []:
            if not isinstance(group, dict):
                continue
            db.execute('''INSERT INTO metric_windows(scope,producer,generation,observed_at_ms,cumulative,successes,failures,unknown_count,latency_bucket,latency_count,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                       (scope, group.get('operation'), None, doc.get('observedAtUtcMs'), None, group.get('successes') or 0,
                        group.get('failures') or 0, 0, None, group.get('latencyCount') or 0, identity))
        storage = doc.get('storage') or {}
        if isinstance(storage, dict) and type(storage.get('generation')) is int:
            token = storage.get('instanceToken')
            known = storage.get('instanceTokenKnown') is True and type(token) is int
            producer = f'storage:{token}' if known else 'storage:unknown'
            buckets = storage.get('buckets')
            if buckets == {}:  # Native JSON may encode an empty Lua table as {}.
                buckets = []
            complete = (isinstance(buckets, list) and doc.get('omittedStorageBuckets', 0) == 0
                        and storage.get('droppedPageObservations', 0) == 0)
            attempts = 0
            for bucket in buckets if isinstance(buckets, list) else []:
                if not isinstance(bucket, dict):
                    complete = False
                elif bucket.get('methodName') == 'Activity':
                    continue  # Local timing observations issue no storage request.
                elif (bucket.get('group') not in ('Get', 'Set', 'Delete', 'List', 'ListSorted')
                      or type(bucket.get('attempts')) is not int or bucket['attempts'] < 0):
                    complete = False
                else:
                    attempts += bucket['attempts']
            db.execute('''INSERT INTO metric_windows(scope,producer,generation,observed_at_ms,cumulative,successes,failures,unknown_count,latency_bucket,latency_count,source_ref)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                       (scope, producer, storage['generation'], doc.get('observedAtUtcMs'),
                        attempts if complete and known else None, 0, 0, 0 if complete and known else 1, None, 0, identity))

    def finish(self):
        db = connect(self.partial)
        try:
            if meta_map(db).get('completion_state') != 'BUILDING':
                raise ContractError('DATASET_STATE')
            _meta(db, {'completion_state': 'VALIDATING', 'profile': self.profile,
                       'identity_policy_version': 'HMAC_SCOPE_V1' if self.profile == 'ANALYTICS' else 'OWNER_INSPECTION_V1'})
            for reason, count in self.counts.items():
                db.execute('INSERT INTO quality_intervals(scope,channel,reason,count,note) VALUES(?,?,?,?,?)',
                           ('', 'import', reason.upper(), count, ''))
            package_id = mark_ready(db, None, self.as_of)
            db.commit()
        except Exception:
            db.close()
            failed = self.output.with_suffix(self.output.suffix + '.partial')
            if self.partial.exists() and self.partial != failed:
                self.partial.replace(failed)
            raise
        else:
            db.close()
            # Keep the previous READY dataset if final publication fails.
            # Path.replace replaces an existing destination without a delete gap.
            self.partial.replace(self.output)
        return {'ok': True, 'path': str(self.output), 'counts': self.counts, 'package_id': package_id}


def import_documents(path, documents, profile, secret, world=None, environment=None, as_of=None, cancel=None):
    importer = Importer(path, profile, secret, world, environment, cancel)
    db = connect(importer.partial)
    try:
        for doc in documents:
            importer.add_document(db, doc)
        if as_of is not None:
            importer.as_of = as_of
        db.commit()
    except Exception:
        db.close()
        raise
    db.close()
    return importer.finish()


def import_ndjson(path, source, profile, secret, world=None, environment=None, cancel=None):
    importer = Importer(path, profile, secret, world, environment, cancel)
    db = connect(importer.partial)
    try:
        with open(source, 'rb') as handle:
            for line in handle:
                importer._check_cancel()
                if not line.strip():
                    continue
                if len(line) > 2_100_000:
                    raise ContractError('NDJSON_LINE_TOO_LARGE')
                importer.add_document(db, loads_strict(line))
        db.commit()
    except Exception:
        db.close()
        if importer.partial.exists():
            importer.partial.replace(importer.output.with_suffix(importer.output.suffix + '.partial'))
        raise
    db.close()
    return importer.finish()


def import_json_text(path, text, profile, secret, **kwargs):
    if len(text.encode('utf-8')) > PRETTY_JSON_LIMIT:
        raise ContractError('JSON_TOO_LARGE_USE_NDJSON')
    value = loads_strict(text)
    documents = value if isinstance(value, list) else [value]
    return import_documents(path, documents, profile, secret, **kwargs)
