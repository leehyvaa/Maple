"""Additive resilience archive and notification policy. No game DB or remote admin API.

Events contain shapes, never account payloads. An acknowledgement is issued only by
Archive after this module's writes and the document receipt commit together.
"""
import copy
import hashlib
import json
from pathlib import Path
import re
import time
from storage_shapes import normalize_shape, shape_hash


DEFAULT_CONFIG = dict(version=1, minimum_samples=100, watch_minimum_samples=30,
                      minimum_numerator=2, rate_threshold=.01, relative_multiplier=3,
                      relative_minimum_numerator=3, watch_seconds=7200,
                      report_seconds=900, heartbeat_seconds=300, verify_days=3,
                      verify_minimum_evaluations=100, market_consecutive_failures=3,
                      market_coalesce_seconds=1800, previous_builds={}, build_successors={})
EVENT_TYPES = set(('LOAD_FAILED WRITE_UNCERTAIN WRITE_BUDGET_EXCEEDED REQUEST_EXCEPTION REPAIRED ITEM_ISOLATED '
                  'DOMAIN_ISOLATED ISOLATION_RELEASED WRITE_ROLLFORWARD '
                  'WRITE_ROLLBACK_COMPENSATED RETRY_RECOVERED CATALOG_INVALID CATALOG_FALLBACK '
                  'SHADOW_WOULD_REJECT SLOW_RESPONSE TERMINAL').split())
METRICS = set(('login_attempted login_succeeded login_failed login_degraded request_completed '
               'request_failed request_slow request_max_ms request_inflight request_unknown '
               'client_wait_eligible client_wait_timeout commit_success commit_failed '
               'commit_unknown commit_exhausted rule_evaluated auto_action '
                'client_recovery_occurrences shape_captured shape_incomplete shape_capture_failed').split())
RATES = {'loadFailureRate': ('login_failed', 'login_attempted'),
         'degradedLoginRate': ('login_degraded', 'login_attempted'),
         'requestErrorRate': ('request_failed', 'request_completed'),
         'slowResponseRate': ('request_slow', 'request_completed'),
         'clientWaitTimeoutRate': ('client_wait_timeout', 'client_wait_eligible')}
TOKEN = re.compile(r'[A-Za-z0-9_./:@+-]{1,160}')
LOCATION = re.compile(r'[A-Za-z0-9_./-]+(?:\.mlua:\d+|:[A-Za-z0-9_]+)')
EVENT_FIELDS = set(('eventId incidentId eventType originEventType code causeCode ruleId ruleRevision '
                    'domain itemPath valueShape ruleLocation failureLocation terminalTransitionLocation '
                    'patchHintId build env profileCode occurredAtUtcMs preFailure postTransition '
                    'requestKind requestOperation requestPhase nativeWriteCode confirmationReadCode '
                    'exceptionType stackFrames severity requestId elapsedMs action producerId detailCode '
                    'evaluatedCount isolatedCount occurrenceCount').split())


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def require(ok, code='RESILIENCE_SCHEMA'):
    if not ok:
        raise ValueError(code)  # Never include rejected values in diagnostics.


def integer(value, minimum=0, maximum=2**53-1):
    return type(value) is int and minimum <= value <= maximum


def validate_event(event, doc):
    require(isinstance(event, dict) and not set(event) - EVENT_FIELDS)
    for field in ('eventId', 'eventType', 'ruleId', 'code', 'domain', 'build', 'env'):
        require(isinstance(event.get(field), str) and TOKEN.fullmatch(event[field]))
    require(event['eventType'] in EVENT_TYPES and event['env'] == doc['environment']
            and event['build'] == doc['buildId'])
    require(integer(event.get('occurredAtUtcMs')) and integer(event.get('ruleRevision', 1), 1))
    for key, value in event.items():
        if key in ('valueShape', 'preFailure', 'postTransition', 'stackFrames'):
            continue
        if key in ('ruleRevision', 'occurredAtUtcMs', 'nativeWriteCode', 'confirmationReadCode', 'elapsedMs'):
            require(integer(value))
        elif key in ('evaluatedCount', 'isolatedCount'):
            require(integer(value, 0, 1000000))
        elif key == 'occurrenceCount':
            require(integer(value, 1, 10000))
        elif key == 'itemPath':
            require(isinstance(value, str) and len(value) <= 160
                    and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\[\*\])?(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[\*\])?)*', value))
        elif key.endswith('Location'):
            require(isinstance(value, str) and len(value) <= 240 and LOCATION.fullmatch(value))
        else:
            require(isinstance(value, str) and TOKEN.fullmatch(value))
    shape = event.get('valueShape', {})
    require(isinstance(shape, dict) and not set(shape) - {'valueType', 'lengthBucket', 'violation', 'version'})
    for key, value in shape.items():
        if key == 'version':
            require(integer(value, 0, 1000))
        else:
            require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_+-]{1,48}', value))
    for field in ('preFailure', 'postTransition'):
        state = event.get(field, {})
        require(isinstance(state, dict) and not set(state) - {
            'LoadComplete', 'LoadSucceeded', 'RequestReady', 'IsLoading', 'UnsafeSession', 'phase'})
        for key, value in state.items():
            require((isinstance(value, str) and TOKEN.fullmatch(value)) if key == 'phase' else type(value) is bool)
    frames = event.get('stackFrames', [])
    require((isinstance(frames, list) or frames == {}) and len(frames) <= 8)
    for frame in frames:
        require(isinstance(frame, dict) and not set(frame) - {'file', 'line', 'function'})
        require(integer(frame.get('line'), 1) and isinstance(frame.get('file'), str)
                and re.fullmatch(r'[A-Za-z0-9_./-]{1,200}', frame['file'])
                and isinstance(frame.get('function'), str) and TOKEN.fullmatch(frame['function']))
    require(len(canonical(event).encode()) <= 4096)


def validate_document(doc):
    if 'resilienceVersion' not in doc:
        return
    require(doc['resilienceVersion'] == 1 and doc.get('coverage') == 'RESILIENCE_V1')
    require(isinstance(doc.get('buildId'), str) and TOKEN.fullmatch(doc['buildId']))
    # A new producer must not smuggle raw account data into the legacy health envelope.
    require(not set(doc) - {'kind', 'schemaVersion', 'sampleId', 'worldId', 'environment', 'buildId',
                           'observedAtUtcMs', 'coverage', 'resilienceVersion', 'resilienceEvents',
                           'resilienceWindow', 'resilienceShapes', 'groups', 'activeProfiles', 'transportAcknowledged'})
    require(doc.get('groups', []) == [] and doc.get('activeProfiles', {}) == {})
    events = doc.get('resilienceEvents', [])
    require((isinstance(events, list) or events == {}) and len(events) <= 32)
    for event in events:
        validate_event(event, doc)
    shapes = doc.get('resilienceShapes', [])
    require((type(shapes) is list or shapes == {}) and len(shapes) <= 4)
    for shape in shapes:
        normalize_shape(shape)
    window = doc.get('resilienceWindow')
    if window is not None:
        require(isinstance(window, dict) and not set(window) - {
            'producerId', 'generation', 'sequence', 'windowStartedAtUtcMs', 'windowEndedAtUtcMs',
            'counters', 'activeSessions', 'droppedEvents', 'droppedWindows', 'droppedCounters',
            'reportingEnabled', 'countersEnabled', 'flagApplications', 'droppedShapes'})
        require(isinstance(window.get('producerId'), str) and TOKEN.fullmatch(window['producerId']))
        for field in ('generation', 'sequence', 'windowStartedAtUtcMs', 'windowEndedAtUtcMs',
                      'activeSessions', 'droppedEvents', 'droppedWindows', 'droppedCounters'):
            require(integer(window.get(field)))
        require(0 < window['windowEndedAtUtcMs'] - window['windowStartedAtUtcMs'] <= 300000)
        require(integer(window.get('droppedShapes', 0)))
        for field in ('reportingEnabled', 'countersEnabled'):
            require(type(window.get(field)) is bool)
        counters = window.get('counters')
        require((isinstance(counters, list) or counters == {}) and len(counters) <= 256)
        seen = set()
        for item in counters:
            require(isinstance(item, dict) and set(item) == {'metric', 'operation', 'value'})
            require(item['metric'] in METRICS and isinstance(item['operation'], str)
                    and TOKEN.fullmatch(item['operation']) and integer(item['value']))
            key = (item['metric'], item['operation'])
            require(key not in seen)
            seen.add(key)
        applications = window.get('flagApplications', [])
        require((isinstance(applications, list) or applications == {}) and len(applications) <= 32)
        for item in applications:
            require(isinstance(item, dict) and not set(item) - {'flagId', 'revision', 'effectiveValue', 'source', 'atUtcMs', 'buildId', 'worldInstanceId', 'snapshotVerified'})
            require(isinstance(item.get('flagId'), str) and re.fullmatch(r'RESILIENCE_[A-Z0-9_]+', item['flagId']))
            require(integer(item.get('revision')) and integer(item.get('atUtcMs')) and type(item.get('effectiveValue')) is bool)
            require(item.get('source') in ('COMMITTED_OFF_HINT', 'VERIFIED_SNAPSHOT', 'LOCAL_COMMIT'))
            require(type(item.get('snapshotVerified', False)) is bool)
            for field in ('buildId', 'worldInstanceId'):
                require(isinstance(item.get(field), str) and TOKEN.fullmatch(item[field]))
    require(len(canonical(doc).encode()) <= 65536)


class ResilienceEngine:
    def __init__(self, config=None, config_path=None):
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        self.config_path = Path(config_path) if config_path else None
        self.configuration_error = ''
        if config is not None:
            self._validate_config(config)
            self.config = copy.deepcopy(config)
        if config_path:
            self.reload_configuration()

    @staticmethod
    def _validate_config(config):
        require(isinstance(config, dict) and set(config) == set(DEFAULT_CONFIG), 'RESILIENCE_CONFIG')
        for key in DEFAULT_CONFIG:
            value = config[key]
            if key in ('previous_builds', 'build_successors'):
                require(isinstance(value, dict), 'RESILIENCE_CONFIG')
                for build, other in value.items():
                    require(isinstance(build, str) and TOKEN.fullmatch(build), 'RESILIENCE_CONFIG')
                    targets = other if key == 'build_successors' else [other]
                    require(isinstance(targets, list) and all(isinstance(x, str) and TOKEN.fullmatch(x) for x in targets), 'RESILIENCE_CONFIG')
            elif key in ('rate_threshold', 'relative_multiplier'):
                require(type(value) in (int, float) and 0 < value <= (1 if key == 'rate_threshold' else 100), 'RESILIENCE_CONFIG')
            else:
                require(integer(value, 0 if key == 'watch_seconds' else 1, 31536000), 'RESILIENCE_CONFIG')
        require(config['version'] == 1, 'RESILIENCE_CONFIG')

    def reload_configuration(self):
        if not self.config_path:
            return True
        try:
            value = json.loads(self.config_path.read_text(encoding='utf-8'))
            self._validate_config(value)
        except (OSError, ValueError, TypeError):
            self.configuration_error = 'INVALID_CONFIG_LAST_GOOD_RETAINED'
            return False
        self.config = value
        self.configuration_error = ''
        return True

    def install(self, db):
        columns = {row[1] for row in db.execute('PRAGMA table_info(alerts)')}
        if 'environment' not in columns:
            db.execute("ALTER TABLE alerts ADD COLUMN environment TEXT NOT NULL DEFAULT 'UNKNOWN'")
        for column in ('revision', 'delivered_revision'):
            if column not in columns:
                db.execute(f'ALTER TABLE alerts ADD COLUMN {column} INTEGER NOT NULL DEFAULT ' + ('1' if column == 'revision' else '0'))
        db.executescript('''
          CREATE TABLE IF NOT EXISTS resilience_events(
            scope TEXT NOT NULL,event_id TEXT NOT NULL,payload_hash TEXT NOT NULL,
            root_fingerprint TEXT NOT NULL,fingerprint TEXT NOT NULL,build TEXT NOT NULL,
            observed REAL NOT NULL,body TEXT NOT NULL,PRIMARY KEY(scope,event_id));
          CREATE INDEX IF NOT EXISTS resilience_event_root ON resilience_events(root_fingerprint,observed);
          CREATE TABLE IF NOT EXISTS resilience_windows(
            scope TEXT NOT NULL,producer TEXT NOT NULL,generation INTEGER NOT NULL,sequence INTEGER NOT NULL,
            build TEXT NOT NULL,started REAL NOT NULL,ended REAL NOT NULL,body TEXT NOT NULL,
            PRIMARY KEY(scope,producer,generation,sequence));
          CREATE TABLE IF NOT EXISTS resilience_builds(
            scope TEXT NOT NULL,build TEXT NOT NULL,first_seen REAL NOT NULL,PRIMARY KEY(scope,build));
          CREATE INDEX IF NOT EXISTS resilience_window_build ON resilience_windows(scope,build,ended);
          CREATE TABLE IF NOT EXISTS resilience_rules(
            root_fingerprint TEXT PRIMARY KEY,scope TEXT NOT NULL,rule_id TEXT NOT NULL,state TEXT NOT NULL,
            patched_build TEXT,patched_at REAL,operator TEXT,verified_at REAL);
          CREATE TABLE IF NOT EXISTS resilience_notices(
            id TEXT PRIMARY KEY,kind TEXT NOT NULL,created REAL NOT NULL);
          CREATE TABLE IF NOT EXISTS resilience_audit(
            id INTEGER PRIMARY KEY AUTOINCREMENT,root_fingerprint TEXT NOT NULL,action TEXT NOT NULL,
            build TEXT NOT NULL,operator TEXT NOT NULL,created REAL NOT NULL);
          CREATE TABLE IF NOT EXISTS resilience_market(
            scope TEXT NOT NULL,alert_code TEXT NOT NULL,bucket INTEGER NOT NULL,event_id TEXT NOT NULL,
            producer TEXT NOT NULL,build TEXT NOT NULL,detail_code TEXT NOT NULL,
            PRIMARY KEY(scope,event_id));
          CREATE TABLE IF NOT EXISTS resilience_market_state(
            scope TEXT NOT NULL,producer TEXT NOT NULL,streak INTEGER NOT NULL,last_observed REAL NOT NULL,
            PRIMARY KEY(scope,producer));
          CREATE INDEX IF NOT EXISTS resilience_market_bucket ON resilience_market(scope,alert_code,bucket);
          CREATE TABLE IF NOT EXISTS resilience_shapes(
            scope TEXT NOT NULL,build TEXT NOT NULL,domain TEXT NOT NULL,shape_hash TEXT NOT NULL,
            body TEXT NOT NULL,first_seen REAL NOT NULL,last_seen REAL NOT NULL,observations INTEGER NOT NULL,
            PRIMARY KEY(scope,build,domain,shape_hash));
          CREATE TABLE IF NOT EXISTS resilience_shape_documents(
            scope TEXT NOT NULL,sample_id TEXT NOT NULL,PRIMARY KEY(scope,sample_id));
        ''')

    def notice(self, db, scope, kind, key, content, now):
        identity = digest([scope, kind, key])
        db.execute('INSERT OR IGNORE INTO resilience_notices VALUES(?,?,?)', (identity, kind, now))
        if db.execute('SELECT changes()').fetchone()[0]:
            environment = json.loads(scope)[1]
            body = dict(content=f'DungeonExplorers [{environment}] {content}'[:1900], allowed_mentions={'parse': []})
            db.execute('INSERT INTO alerts(id,body,due,environment) VALUES(?,?,?,?)',
                       (identity, canonical(body), now, environment))

    def ingest(self, db, doc, scope):
        if 'resilienceVersion' not in doc:
            return
        shapes = doc.get('resilienceShapes', [])
        if shapes:
            db.execute('INSERT OR IGNORE INTO resilience_shape_documents VALUES(?,?)', (scope, doc['sampleId']))
            if not db.execute('SELECT changes()').fetchone()[0]:
                shapes = []
        for shape in shapes:
            safe = normalize_shape(shape)
            at = doc['observedAtUtcMs'] / 1000
            db.execute('''INSERT INTO resilience_shapes VALUES(?,?,?,?,?,?,?,1)
                ON CONFLICT(scope,build,domain,shape_hash) DO UPDATE SET
                last_seen=MAX(last_seen,excluded.last_seen),observations=observations+1''',
                (scope, doc['buildId'], safe['domain'], shape_hash(safe), canonical(safe), at, at))
        for event in doc.get('resilienceEvents', []):
            body = canonical(event)
            payload_hash = digest(event)
            old = db.execute('SELECT payload_hash FROM resilience_events WHERE scope=? AND event_id=?', (scope, event['eventId'])).fetchone()
            if old:
                require(old[0] == payload_hash, 'RESILIENCE_EVENT_CONFLICT')
                continue
            root = digest([scope, event['ruleId'], event['eventType'], event['code'], event['domain'],
                           event.get('itemPath', ''), event.get('valueShape', {})])
            fingerprint = digest([root, event['build'], event.get('ruleRevision', 1)])
            at = event['occurredAtUtcMs'] / 1000
            db.execute('INSERT INTO resilience_events VALUES(?,?,?,?,?,?,?,?)',
                       (scope, event['eventId'], payload_hash, root, fingerprint, event['build'], at, body))
            db.execute("INSERT OR IGNORE INTO resilience_rules(root_fingerprint,scope,rule_id,state) VALUES(?,?,?,'OPEN')", (root, scope, event['ruleId']))
            state, patched_build, patched_at = db.execute('SELECT state,patched_build,patched_at FROM resilience_rules WHERE root_fingerprint=?', (root,)).fetchone()
            successors = self.config['build_successors'].get(patched_build, [])
            regression = (state in ('PATCHED', 'VERIFIED', 'REGRESSED') and at >= patched_at
                          and event['build'] in [patched_build] + successors)
            if regression:
                db.execute("UPDATE resilience_rules SET state='REGRESSED',verified_at=NULL WHERE root_fingerprint=?", (root,))
            terminal = event['eventType'] == 'TERMINAL'
            economic = event.get('severity') == 'SEV1'
            severity = 'SEV1' if terminal or economic or regression else 'SEV2'
            playbook = 'PB2' if terminal else ('PB1' if event['eventType'] in ('WRITE_UNCERTAIN', 'WRITE_ROLLFORWARD') else 'PB3')
            display_type = event['eventType']
            shared_mail_quota = False
            settlement_quota = False
            if event['eventType'] == 'CATALOG_INVALID':
                playbook = 'PB5 카탈로그 기능 차단'
            elif event['eventType'] == 'WRITE_BUDGET_EXCEEDED':
                playbook = 'PB4 로그인 쓰기 예산 초과'
            elif event['eventType'] == 'CATALOG_FALLBACK':
                # Retain old producer ingestion without claiming the new build restores a full catalog copy.
                playbook = 'PB5 구버전 카탈로그 fallback'
            elif event['ruleId'] == 'MAIL.LOGIN.REGISTRY' and event['eventType'] in ('LOAD_FAILED', 'ISOLATION_RELEASED'):
                # The shared registry read failed; the player's account login remains successful.
                playbook = 'PB6 경제 데이터 격리'
                display_type = '공유우편 확인 실패' if event['eventType'] == 'LOAD_FAILED' else '공유우편 확인 복구'
                if event.get('confirmationReadCode') == 1000005:
                    severity, playbook = 'SEV1', 'PB4 크레딧 소진'
                    shared_mail_quota = True
            elif event['ruleId'] == 'PERSIST.LOGIN.SETTLEMENT':
                # A deferred original settlement does not turn a successful account login into a failure.
                playbook = 'PB1' if event['eventType'] == 'WRITE_UNCERTAIN' else 'PB6 경제 데이터 격리'
                display_type = {'LOAD_FAILED': '로그인 정산 확인 지연',
                                'WRITE_UNCERTAIN': '로그인 정산 저장 결과 불명',
                                'DOMAIN_ISOLATED': '로그인 정산 보호',
                                'ISOLATION_RELEASED': '로그인 정산 확인 복구'}.get(event['eventType'], event['eventType'])
                if event.get('confirmationReadCode') == 1000005 or event.get('nativeWriteCode') == 1000005:
                    severity, playbook = 'SEV1', 'PB4 크레딧 소진'
                    settlement_quota = True
            if event.get('requestKind') == 'CLIENT_REPORTED':
                # A client observation, including recurrence, is never proof of server/economic loss.
                severity, playbook = 'SEV2', 'PB3 클라이언트 화면 관측'
                display_type = 'UI 관측 생략' if event.get('action') == 'OBSERVATION_DROPPED' else 'UI 예외 자동 대처'
            detail = (f"{severity} {playbook} {'REGRESSION ' if regression else ''}{display_type} "
                      f"rule={event['ruleId']} code={event['code']} build={event['build']}\n"
                      f"root={root[:16]} fingerprint={fingerprint[:16]} incident={event.get('incidentId', '')}\n"
                      f"ruleLocation={event.get('ruleLocation', 'UNKNOWN')} transition={event.get('terminalTransitionLocation', 'NONE')} "
                      f"patch={event.get('patchHintId', 'INSPECT_RULE')}\n"
                      f"observations={event.get('occurrenceCount', 1)} source={event.get('requestKind', 'SERVER')}\n"
                      f"pre={canonical(event.get('preFailure', {}))} post={canonical(event.get('postTransition', {}))}")
            if event['ruleId'] == 'MARKET.PERIODIC_SETTLEMENT':
                self.market_notice(db, scope, event, at)
            else:
                # A prior timeout has the same wrapper code. It must not consume the first quota alert.
                kind = ('SHARED_MAIL_QUOTA' if shared_mail_quota else 'LOGIN_SETTLEMENT_QUOTA' if settlement_quota
                        else 'REGRESSION' if regression else 'FIRST_EVENT')
                self.notice(db, scope, kind, fingerprint, detail, at)
        window = doc.get('resilienceWindow')
        if window:
            identity = (scope, window['producerId'], window['generation'], window['sequence'])
            body = canonical(window)
            old = db.execute('SELECT body,build FROM resilience_windows WHERE scope=? AND producer=? AND generation=? AND sequence=?', identity).fetchone()
            require(not old or (old[0] == body and old[1] == doc['buildId']), 'RESILIENCE_WINDOW_CONFLICT')
            db.execute('INSERT OR IGNORE INTO resilience_windows VALUES(?,?,?,?,?,?,?,?)',
                       identity + (doc['buildId'], window['windowStartedAtUtcMs']/1000, window['windowEndedAtUtcMs']/1000, body))
            db.execute('INSERT OR IGNORE INTO resilience_builds VALUES(?,?,?)', (scope, doc['buildId'], window['windowEndedAtUtcMs']/1000))

    def market_notice(self, db, scope, event, now):
        # One alert identity across instances/builds. Repeats edit its existing Discord message.
        code = event['code']
        producer = event.get('producerId', 'UNKNOWN')
        previous = db.execute('SELECT streak,last_observed FROM resilience_market_state WHERE scope=? AND producer=?', (scope, producer)).fetchone()
        # Late delivery cannot reconstruct an unobserved streak or reset a newer outcome.
        if previous and now < previous[1]:
            return
        if code in ('SUCCESS', 'NO_CHANGE'):
            db.execute('INSERT OR REPLACE INTO resilience_market_state VALUES(?,?,0,?)', (scope, producer, now))
            return
        immediate = (code in ('1000005', 'MARKET_STORAGE_CAPACITY', 'MARKET_CATALOG_INVALID',
                             'MARKET_DECODE_FAILED', 'MARKET_PART_MISSING', 'MARKET_SETTLEMENT_FAILED') or event.get('detailCode') == '1000005')
        transient = code in ('1000001', '1000004', '1000006') or event.get('detailCode') in ('1000001', '1000004', '1000006')
        if not immediate and not transient:
            return
        streak = (previous[0] if previous and now-previous[1] <= self.config['heartbeat_seconds'] else 0)+1
        db.execute('INSERT OR REPLACE INTO resilience_market_state VALUES(?,?,?,?)', (scope, producer, streak, now))
        if not immediate and streak < self.config['market_consecutive_failures']:
            return
        if not immediate:
            code = 'MARKET_PERIODIC_TRANSIENT_FAILURE'
        elif event.get('detailCode') == '1000005':
            code = '1000005'
        latest_bucket = db.execute('SELECT MAX(bucket) FROM resilience_market WHERE scope=? AND alert_code=?', (scope, code)).fetchone()[0]
        bucket = (latest_bucket if latest_bucket is not None and now-latest_bucket < self.config['market_coalesce_seconds']
                  else int(now))
        db.execute('INSERT INTO resilience_market VALUES(?,?,?,?,?,?,?)',
                   (scope, code, bucket, event['eventId'], event.get('producerId', 'UNKNOWN'),
                    event['build'], event.get('detailCode', 'UNKNOWN')))
        rows = db.execute('SELECT producer,build,detail_code FROM resilience_market WHERE scope=? AND alert_code=? AND bucket=?', (scope, code, bucket)).fetchall()
        builds, details = {}, {}
        for producer, build, native in rows:
            builds[build] = builds.get(build, 0)+1
            details[native] = details.get(native, 0)+1
        severity = 'SEV1' if code == '1000005' else 'SEV2'
        playbook = ('PB4 크레딧 소진' if code == '1000005' else
                    'PB5 카탈로그 기능 차단' if code == 'MARKET_CATALOG_INVALID' else
                    'PB7 결과 불명 쓰기 장기화')
        content = (f"{severity} {playbook} MARKET_PERIODIC_SETTLEMENT alertCode={code} "
                   f"servers={len({r[0] for r in rows})} occurrences={len(rows)} window=30m "
                   f"builds={canonical(builds)} details={canonical(details)}")
        identity = digest([scope, 'MARKET', [code, bucket]])
        self.notice(db, scope, 'MARKET', [code, bucket], content, now)
        if len(rows) > 1:
            environment = json.loads(scope)[1]
            body = canonical(dict(content=f'DungeonExplorers [{environment}] {content}'[:1900], allowed_mentions={'parse': []}))
            db.execute("UPDATE alerts SET body=?,revision=revision+1,state=CASE WHEN state='SENT' THEN 'EDIT_PENDING' ELSE state END,due=CASE WHEN state='SENT' THEN ? ELSE due END WHERE id=?", (body, now, identity))

    @staticmethod
    def totals(db, scope, build, since, until):
        values, gauges = {}, {}
        for producer, generation, raw in db.execute('SELECT producer,generation,body FROM resilience_windows WHERE scope=? AND build=? AND ended>? AND ended<=? ORDER BY ended', (scope, build, since, until)):
            window = json.loads(raw)
            if not window['countersEnabled']:
                continue
            for item in window['counters']:
                key = (item['operation'], item['metric'])
                if item['metric'] == 'request_inflight':
                    gauges[(producer, generation, key)] = item['value']
                    continue
                values[key] = (max(values.get(key, 0), item['value']) if item['metric'].endswith('_max_ms')
                               else values.get(key, 0) + item['value'])
        for (_, _, key), value in gauges.items():
            values[key] = values.get(key, 0) + value
        return values

    def tick(self, archive, now=None):
        now = time.time() if now is None else now
        self.reload_configuration()
        cfg = self.config
        with archive.connect() as db:
            for scope, build, first in db.execute('SELECT scope,build,first_seen FROM resilience_builds').fetchall():
                totals = self.totals(db, scope, build, now-cfg['report_seconds'], now)
                watch = first <= now < first+cfg['watch_seconds']
                minimum = cfg['watch_minimum_samples'] if watch else cfg['minimum_samples']
                operations = {key[0] for key in totals}
                bucket = int(now // cfg['report_seconds'])
                summaries = []
                previous = cfg['previous_builds'].get(build)
                baseline_end = db.execute('SELECT MAX(ended) FROM resilience_windows WHERE scope=? AND build=? AND ended<=?', (scope, previous, now)).fetchone()[0] if previous else None
                baseline = self.totals(db, scope, previous, baseline_end-cfg['report_seconds'], baseline_end) if baseline_end else {}
                for operation in sorted(operations):
                    for name, (numerator, denominator) in RATES.items():
                        n, d = totals.get((operation, numerator), 0), totals.get((operation, denominator), 0)
                        if not d and not n:
                            continue
                        qualified = d >= minimum and n >= cfg['minimum_numerator']
                        ratio = n/d if d else None
                        bn, bd = baseline.get((operation, numerator), 0), baseline.get((operation, denominator), 0)
                        relative = (qualified and n >= cfg['relative_minimum_numerator'] and bd >= minimum
                                    and bn > 0 and ratio >= cfg['relative_multiplier'] * bn/bd)
                        summaries.append(dict(metric=name, operation=operation, numerator=n, denominator=d,
                                              rate=ratio, qualified=qualified, sampleStatus='SUFFICIENT' if d >= minimum else 'INSUFFICIENT_SAMPLE',
                                              baselineNumerator=bn, baselineDenominator=bd, baselineWindowEnd=baseline_end))
                        if qualified and (ratio > cfg['rate_threshold'] or relative):
                            self.notice(db, scope, 'RATE:'+name, [build, operation, bucket],
                                        f'SEV2 PB3 {name} operation={operation} build={build} n={n}/{d} rate={ratio:.6f} '
                                        f'relative3x={relative} baseline={bn}/{bd} window=15m', now)
                    exhausted = totals.get((operation, 'commit_exhausted'), 0)
                    if exhausted:
                        self.notice(db, scope, 'CREDIT_EXHAUSTED', [build, operation, bucket],
                                    f'SEV1 PB1 1000005 operation={operation} count={exhausted} build={build}', now)
                if watch and now-first >= cfg['report_seconds']:
                    top = db.execute('SELECT fingerprint,COUNT(*) n FROM resilience_events WHERE scope=? AND build=? AND observed>? AND observed<=? GROUP BY fingerprint ORDER BY n DESC LIMIT 3',
                                     (scope, build, now-7200, now)).fetchall()
                    cumulative = self.totals(db, scope, build, first-60, now)
                    compact_totals = {metric: sum(value for (_, name), value in cumulative.items() if name == metric)
                                      for metric in sorted({name for _, name in cumulative}) if metric != 'request_max_ms'}
                    sample_rows = sorted(summaries, key=lambda row: (row['rate'] or 0, row['numerator']), reverse=True)[:5]
                    sample_rows = [dict(metric=row['metric'], op=row['operation'], n=row['numerator'],
                                        d=row['denominator'], sample=row['sampleStatus']) for row in sample_rows]
                    self.notice(db, scope, 'WATCH_REPORT', [build, bucket],
                                f'SEV3 PB3 15m report build={build} coverage=OBSERVED_ONLY '
                                f'top3={canonical(top)} cumulative2h={canonical(compact_totals)} '
                                f'rates15m={canonical(sample_rows)} otherRateGroups={max(0, len(summaries)-len(sample_rows))}', now)
            latest = db.execute('SELECT scope,producer,generation,MAX(ended),MAX(sequence) FROM resilience_windows GROUP BY scope,producer,generation').fetchall()
            for scope, producer, generation, ended, sequence in latest:
                if now-ended >= cfg['heartbeat_seconds']:
                    self.notice(db, scope, 'OBSERVATION_GAP', [producer, generation, sequence],
                                f'SEV2 PB4 OBSERVATION_GAP producer={producer} lastObserved={ended} '
                                'heartbeat missing >=5m; lifecycle and traffic are unknown', now)
            for scope, producer, generation, sequence, raw in db.execute('SELECT scope,producer,generation,sequence,body FROM resilience_windows WHERE ended>? AND ended<=?', (now-cfg['report_seconds'], now)).fetchall():
                window = json.loads(raw)
                loss = {key: window[key] for key in ('droppedEvents', 'droppedWindows', 'droppedCounters') if window[key]}
                if loss:
                    self.notice(db, scope, 'OBSERVATION_LOSS', [producer, generation, sequence],
                                f'SEV2 PB4 OBSERVATION_LOSS producer={producer} loss={canonical(loss)} rates=INCOMPLETE', now)
            # Repeats are summaries; first occurrence remains immediate and durable.
            for duration, name in ((3600, 'HOURLY_REPEAT'), (86400, 'DAILY_REPEAT')):
                end = int(now//duration)*duration
                for scope, fingerprint, count in db.execute('SELECT scope,fingerprint,COUNT(*) FROM resilience_events WHERE observed>=? AND observed<? GROUP BY scope,fingerprint HAVING COUNT(*)>1', (end-duration, end)).fetchall():
                    self.notice(db, scope, name, [fingerprint, end], f'SEV3 PB3 {name} fingerprint={fingerprint} count={count}', now)

    def mark_patched(self, archive, root, build, operator, now=None):
        require(isinstance(build, str) and TOKEN.fullmatch(build) and isinstance(operator, str) and TOKEN.fullmatch(operator))
        now = time.time() if now is None else now
        with archive.connect() as db:
            require(db.execute('SELECT 1 FROM resilience_rules WHERE root_fingerprint=?', (root,)).fetchone(), 'UNKNOWN_RULE')
            db.execute("UPDATE resilience_rules SET state='PATCHED',patched_build=?,patched_at=?,operator=?,verified_at=NULL WHERE root_fingerprint=?", (build, now, operator, root))
            db.execute('INSERT INTO resilience_audit(root_fingerprint,action,build,operator,created) VALUES(?,?,?,?,?)', (root, 'PATCHED', build, operator, now))
        return {'ok': True, 'state': 'PATCHED', 'rootFingerprint': root}

    def verify(self, archive, root, now=None):
        now = time.time() if now is None else now
        with archive.connect() as db:
            row = db.execute('SELECT scope,rule_id,state,patched_build,patched_at FROM resilience_rules WHERE root_fingerprint=?', (root,)).fetchone()
            require(row is not None, 'UNKNOWN_RULE')
            scope, rule, state, build, patched = row
            if state != 'PATCHED':
                return {'verified': False, 'reason': 'NOT_PATCHED'}
            rows = db.execute('SELECT producer,generation,sequence,started,ended,body FROM resilience_windows WHERE scope=? AND build=? AND ended>? AND ended<=? ORDER BY producer,generation,sequence', (scope, build, patched, now)).fetchall()
            coverage, samples, previous = set(), 0, {}
            invalid = False
            for producer, generation, seq, started, ended, raw in rows:
                window = json.loads(raw)
                key = (producer, generation)
                last = previous.get(key)
                if last and (seq != last[0]+1 or started-last[1] > self.config['heartbeat_seconds']):
                    invalid = True
                previous[key] = (seq, ended)
                invalid |= any(window[k] for k in ('droppedEvents', 'droppedWindows', 'droppedCounters')) or not window['countersEnabled']
                n = sum(x['value'] for x in window['counters'] if x['metric'] == 'rule_evaluated' and x['operation'] == rule)
                if n:
                    coverage.add(int(ended//86400))
                    samples += n
            enough = (now-patched >= self.config['verify_days']*86400 and len(coverage) >= self.config['verify_days']
                      and samples >= self.config['verify_minimum_evaluations'] and previous
                      and max(x[1] for x in previous.values()) > now-self.config['heartbeat_seconds'] and not invalid)
            # Require observed coverage across the verification interval, not one isolated sample per day.
            coverage_end = max(patched, now-self.config['verify_days']*86400)
            for started, ended in sorted((r[3], r[4]) for r in rows if r[4] >= coverage_end):
                if started > coverage_end+self.config['heartbeat_seconds']:
                    enough = False
                coverage_end = max(coverage_end, ended)
            enough = enough and coverage_end > now-self.config['heartbeat_seconds']
            if not enough:
                return {'verified': False, 'reason': 'INSUFFICIENT_COVERAGE', 'evaluations': samples, 'observedDays': len(coverage)}
            db.execute("UPDATE resilience_rules SET state='VERIFIED',verified_at=? WHERE root_fingerprint=?", (now, root))
            db.execute('INSERT INTO resilience_audit(root_fingerprint,action,build,operator,created) VALUES(?,?,?,?,?)', (root, 'VERIFIED', build, 'coverage-policy', now))
            return {'verified': True, 'state': 'VERIFIED'}

    def status(self, archive):
        with archive.connect() as db:
            return {'configurationError': self.configuration_error, 'configuration': self.config,
                    'rules': [dict(zip(('rootFingerprint', 'scope', 'ruleId', 'state', 'patchedBuild', 'patchedAt', 'verifiedAt'), row)) for row in db.execute('SELECT root_fingerprint,scope,rule_id,state,patched_build,patched_at,verified_at FROM resilience_rules')],
                    'delivery': dict(db.execute('SELECT state,COUNT(*) FROM alerts GROUP BY state')),
                    'windowCount': db.execute('SELECT COUNT(*) FROM resilience_windows').fetchone()[0]}

    def events(self, archive, root, limit=50):
        require(isinstance(root, str) and re.fullmatch(r'[a-f0-9]{64}', root), 'INVALID_ROOT_FINGERPRINT')
        require(integer(limit, 1, 100), 'INVALID_LIMIT')
        with archive.connect() as db:
            return {'rootFingerprint': root, 'events': [json.loads(row[0]) for row in db.execute(
                'SELECT body FROM resilience_events WHERE root_fingerprint=? ORDER BY observed DESC LIMIT ?', (root, limit))]}
