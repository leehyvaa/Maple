"""Shared contracts for LiveOps analytics documents, events, and filters.

Runtime dependencies are the Python standard library only. This module does not
read secrets from the environment and does not log document bodies.
"""
import hashlib
import hmac
import json
import math
import re
from pathlib import Path


SCHEMA_VERSION = 1
ADAPTER_VERSION = 1
METRIC_VERSION = 1
APP_VERSION = '2.0.0'
KST_OFFSET_MS = 32_400_000
DAY_MS = 86_400_000
PRETTY_JSON_LIMIT = 64 * 1024 * 1024
NDJSON_LINE_LIMIT = 2_100_000
JS_MAX_SAFE_INTEGER = 2**53 - 1
SQLITE_MAX_INTEGER = 2**63 - 1

FORBIDDEN_PAYLOAD_KEYS = {
    'chat', 'message_body', 'email', 'ip', 'token', 'authorization', 'webhook',
    'password', 'receipt_raw', 'save_payload', 'profilecode', 'profile_code',
    'discord', 'secret',
}
AUTHORITIES = {'SERVER_COMMITTED', 'SERVER_OBSERVED', 'CLIENT_REPORTED', 'LEGACY_IMPORT'}
ENVIRONMENTS = {'MAKER', 'PUBLISHED'}
PROFILES = {'ANALYTICS', 'OWNER_INSPECTION'}


class ContractError(ValueError):
    def __init__(self, code, retryable=False):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def sha256_text(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def subject_key(secret, scope, profile_code):
    if not secret or not profile_code:
        raise ContractError('SUBJECT_KEY_UNAVAILABLE')
    return hmac.new(secret.encode('utf-8'), canonical([scope, profile_code]).encode('utf-8'), hashlib.sha256).hexdigest()


def kst_day_index(utc_ms):
    return math.floor((utc_ms + KST_OFFSET_MS) / DAY_MS)


def parse_kst_day_start(day_text):
    match = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', day_text or '')
    if not match:
        raise ContractError('DATE_INVALID')
    year, month, day = (int(part) for part in match.groups())
    # Howard Hinnant civil-from-days, then shift the KST midnight back to UTC.
    y = year - (month <= 2)
    era = (y if y >= 0 else y - 399) // 400
    yoe = y - era * 400
    doy = (153 * (month + (-3 if month > 2 else 9)) + 2) // 5 + day - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    days = era * 146097 + doe - 719468
    utc_ms = days * DAY_MS - KST_OFFSET_MS
    return utc_ms


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def catalog_dir():
    return Path(__file__).resolve().parent


def event_catalog():
    return load_json(catalog_dir() / 'event_catalog.json')


def metric_catalog():
    return load_json(catalog_dir() / 'metric_catalog.json')


def _reject_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ContractError('JSON_DUPLICATE_KEY')
        seen[key] = value
    return seen


def loads_strict(raw):
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode('utf-8')
    try:
        return json.loads(raw, object_pairs_hook=_reject_duplicate_keys, parse_constant=lambda _value: (_ for _ in ()).throw(ContractError('JSON_NON_FINITE')))
    except ContractError:
        raise
    except (UnicodeError, json.JSONDecodeError, TypeError) as exc:
        raise ContractError('JSON_INVALID') from exc


def _check_json_shape(value, depth=0):
    if depth > 12:
        raise ContractError('JSON_TOO_DEEP')
    if isinstance(value, dict):
        if len(value) > 64:
            raise ContractError('JSON_TOO_WIDE')
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > 128:
                raise ContractError('JSON_KEY_INVALID')
            _check_json_shape(item, depth + 1)
    elif isinstance(value, list):
        if len(value) > 128:
            raise ContractError('JSON_ARRAY_TOO_LONG')
        for item in value:
            _check_json_shape(item, depth + 1)
    elif isinstance(value, str):
        if len(value) > 512:
            raise ContractError('JSON_STRING_TOO_LONG')
    elif isinstance(value, bool) or value is None or isinstance(value, int):
        if isinstance(value, int) and not isinstance(value, bool) and abs(value) > SQLITE_MAX_INTEGER:
            raise ContractError('NUMERIC_RANGE_UNSUPPORTED')
    elif isinstance(value, float):
        raise ContractError('JSON_FLOAT_REJECTED')
    else:
        raise ContractError('JSON_TYPE_REJECTED')


def _check_field(spec, value):
    kind = spec['type']
    if kind == 'integer':
        if isinstance(value, bool) or not isinstance(value, int):
            raise ContractError('FIELD_TYPE')
        if abs(value) > SQLITE_MAX_INTEGER:
            raise ContractError('NUMERIC_RANGE_UNSUPPORTED')
    elif kind == 'string':
        if not isinstance(value, str) or len(value) > spec.get('max', 128) or value == '':
            raise ContractError('FIELD_TYPE')
        if spec.get('enum') and value not in spec['enum']:
            raise ContractError('FIELD_ENUM')
    elif kind == 'string_list':
        if not isinstance(value, list) or len(value) > spec.get('max_items', 16):
            raise ContractError('FIELD_TYPE')
        for item in value:
            if not isinstance(item, str) or len(item) > spec.get('max', 64):
                raise ContractError('FIELD_TYPE')
    else:
        raise ContractError('FIELD_SPEC')


def validate_event(event, outer, catalog=None):
    catalog = catalog or event_catalog()
    if not isinstance(event, dict):
        raise ContractError('EVENT_INVALID')
    _check_json_shape(event)
    name = event.get('event_name')
    spec = next((item for item in catalog['events'] if item['event_name'] == name), None)
    if spec is None or not spec.get('enabled', True):
        raise ContractError('EVENT_UNREGISTERED')
    if event.get('event_version') != spec['event_version']:
        raise ContractError('EVENT_VERSION')
    if not isinstance(event.get('event_id'), str) or not 0 < len(event['event_id']) <= 128:
        raise ContractError('EVENT_ID')
    if event.get('source_authority') not in AUTHORITIES:
        raise ContractError('AUTHORITY')
    if event.get('world_id') not in (None, outer['worldId']) or event.get('environment') not in (None, outer['environment']):
        raise ContractError('SCOPE_MISMATCH')
    occurred = event.get('occurred_at_utc_ms', None)
    if occurred is not None and (isinstance(occurred, bool) or not isinstance(occurred, int) or occurred < 0):
        raise ContractError('EVENT_TIME')
    allowed_top = {
        'event_name', 'event_version', 'event_id', 'source_authority', 'occurred_at_utc_ms',
        'world_id', 'environment', 'subject_ref', 'producer_boot_id', 'producer_seq',
        'connection_id', 'run_id', 'operation_id', 'job_id', 'request_id', 'build_id',
        'balance_version', 'level_at_event', 'play_mode', 'payload', 'monotonic_ms',
        'duration_ms', 'sampling_policy', 'inclusion_probability',
    }
    for key in event:
        if key.lower() in FORBIDDEN_PAYLOAD_KEYS or key not in allowed_top:
            raise ContractError('EVENT_FIELD')
    payload = event.get('payload')
    if not isinstance(payload, dict):
        raise ContractError('PAYLOAD')
    allowed = spec['payload']
    for key in payload:
        if key.lower() in FORBIDDEN_PAYLOAD_KEYS or key not in allowed:
            raise ContractError('PAYLOAD_FIELD')
    for key, field in allowed.items():
        if key not in payload:
            if field.get('required'):
                raise ContractError('PAYLOAD_REQUIRED')
            continue
        _check_field(field, payload[key])
    return spec


def validate_batch(doc, catalog=None):
    if not isinstance(doc, dict) or doc.get('kind') != 'DE_ANALYTICS_BATCH' or doc.get('schemaVersion') != 1:
        raise ContractError('BATCH_INVALID')
    _check_json_shape(doc)
    if doc.get('environment') not in ENVIRONMENTS:
        raise ContractError('ENVIRONMENT')
    if not all(isinstance(doc.get(key), str) and 0 < len(doc[key]) <= 128 for key in ('batchId', 'worldId', 'producerBootId')):
        raise ContractError('BATCH_IDENTITY')
    events = doc.get('events')
    if not isinstance(events, list) or not events or len(events) > 128:
        raise ContractError('BATCH_EVENTS')
    encoded = canonical(doc).encode('utf-8')
    if len(encoded) > 65_536 and len(events) > 1:
        # The byte budget is the envelope size, not a silent truncation point.
        raise ContractError('BATCH_TOO_LARGE')
    # Read the catalog once per batch, not once per event.
    catalog = catalog or event_catalog()
    for event in events:
        validate_event(event, doc, catalog)
    return events


def legacy_document_id(doc):
    kind = doc.get('kind')
    id_key = {
        'DE_ACCOUNT_EXPORT': 'exportId', 'DE_LIVEOPS_HEALTH': 'sampleId',
        'DE_ACCOUNT_JOURNAL': 'eventId', 'DE_ACCOUNT_ACTIVITY': 'eventId',
        'DE_ACCOUNT_EXPORT_FAILURE': 'eventId', 'DE_ANALYTICS_BATCH': 'batchId',
    }.get(kind)
    if not id_key or not isinstance(doc.get(id_key), str):
        raise ContractError('LEGACY_IDENTITY')
    if doc.get('environment') not in ENVIRONMENTS or not isinstance(doc.get('worldId'), str):
        raise ContractError('LEGACY_SCOPE')
    scope = canonical([doc['worldId'], doc['environment']])
    identity = sha256_text(canonical([scope, kind, doc[id_key]]))
    return scope, identity


def validate_filters(payload, metric):
    if not isinstance(payload, dict):
        raise ContractError('FILTER_INVALID')
    filters = payload.get('filters') or {}
    if not isinstance(filters, dict) or len(filters) > 20:
        raise ContractError('FILTER_LIMIT')
    allowed = set(metric.get('filters') or [])
    for key in filters:
        if key not in allowed:
            raise ContractError('FILTER_UNSUPPORTED')
    for key in ('from_utc_ms', 'to_utc_ms'):
        if key in filters and (isinstance(filters[key], bool) or not isinstance(filters[key], int)):
            raise ContractError('FILTER_TIME')
    if 'from_utc_ms' in filters and 'to_utc_ms' in filters and filters['from_utc_ms'] >= filters['to_utc_ms']:
        raise ContractError('FILTER_RANGE')
    group_by = payload.get('group_by') or []
    if not isinstance(group_by, list) or len(group_by) > 2:
        raise ContractError('GROUP_LIMIT')
    for key in group_by:
        if key not in (metric.get('group_by') or []):
            raise ContractError('GROUP_UNSUPPORTED')
    page_size = payload.get('page_size', 100)
    if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 500:
        raise ContractError('PAGE_SIZE')
    return filters, group_by, page_size


def neutral_csv(value):
    if isinstance(value, bool):
        text = 'true' if value else 'false'
    elif isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    elif value is None:
        return ''
    else:
        text = str(value)
    if text[:1] in '=+-@\t\r':
        text = "'" + text
    return '"' + text.replace('"', '""') + '"'


def csv_row(values):
    return ','.join(neutral_csv(value) for value in values)


def html_escape(value):
    return (str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;').replace("'", '&#39;'))
