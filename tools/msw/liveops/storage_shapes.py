"""Value-free input-format projection shared by local collector and corpus tools.

The contract contains reviewed static paths only. Wildcards describe known map
or array containers, never raw dictionary keys. Unknown/truncated shapes remain
incomplete; they cannot certify a supported account format.
"""
import hashlib
import json
import math
from pathlib import Path

_CONTRACT_PATH = Path(__file__).with_name('storage_shape_contract.json')
if not _CONTRACT_PATH.exists():
    _CONTRACT_PATH = Path(__file__).resolve().parents[1] / 'fixtures/resilience/storage_shape_contract.json'
CONTRACT = json.loads(_CONTRACT_PATH.read_text(encoding='utf-8'))


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _require(ok):
    if not ok:
        raise ValueError('STORAGE_SHAPE_INVALID')


def _version(value):
    return type(value) in (int, float) and 0 <= value <= 1000 and math.isfinite(value) and value == int(value)


def length_bucket(count):
    for maximum, name in ((0, '0'), (1, '1'), (4, '2_4'), (16, '5_16'), (64, '17_64'), (256, '65_256')):
        if count <= maximum:
            return name
    return '257_PLUS'


def normalize_shape(shape):
    _require(type(shape) is dict and set(shape) == {'shapeVersion', 'domain', 'schemaVersion', 'codec', 'bundle', 'fields', 'incomplete'})
    _require(shape['shapeVersion'] == 1 and type(shape['shapeVersion']) is int)
    _require(type(shape['domain']) is str and shape['domain'] in CONTRACT['domains'] and _version(shape['schemaVersion']))
    _require(type(shape['codec']) is str and shape['codec'] in CONTRACT['codecs']
             and type(shape['bundle']) is str and shape['bundle'] in CONTRACT['bundles'])
    _require(type(shape['incomplete']) is bool)
    rows = shape['fields']
    _require((type(rows) is list or rows == {}) and len(rows) <= CONTRACT['maxFields'])
    paths, result = set(), []
    versions = CONTRACT['schemaVersions'][shape['domain']]
    for row in rows:
        _require(type(row) is dict and not set(row) - {'path', 'valueType', 'lengthBucket', 'schemaVersion'})
        path = row.get('path')
        _require(type(path) is str and path in CONTRACT['domains'][shape['domain']] and path not in paths)
        paths.add(path)
        _require(row.get('valueType') in CONTRACT['types'])
        safe = {'path': path, 'valueType': row['valueType']}
        if 'lengthBucket' in row:
            _require(row['lengthBucket'] in CONTRACT['lengthBuckets'] and row['valueType'] in ('array', 'mixed'))
            safe['lengthBucket'] = row['lengthBucket']
        if 'schemaVersion' in row:
            _require(_version(row['schemaVersion']) and row['valueType'] in ('object', 'mixed'))
            _require(row['schemaVersion'] in versions.get(path, []) or shape['incomplete'])
            safe['schemaVersion'] = int(row['schemaVersion'])
        result.append(safe)
    _require('$' in paths)
    root = next(row for row in result if row['path'] == '$')
    absent = root['valueType'] == 'missing' and shape['schemaVersion'] == 0 and shape['codec'] == 'ABSENT'
    _require(absent or shape['schemaVersion'] in versions.get('$', []) or shape['incomplete'])
    if shape['codec'] == 'UNKNOWN' or shape['bundle'] == 'UNKNOWN':
        _require(shape['incomplete'])
    safe = {key: shape[key] for key in ('shapeVersion', 'domain', 'codec', 'bundle', 'incomplete')}
    safe['schemaVersion'], safe['fields'] = int(shape['schemaVersion']), sorted(result, key=lambda r: r['path'])
    _require(len(canonical(safe).encode('utf-8')) <= CONTRACT['maxShapeBytes'])
    return safe


def shape_hash(shape):
    return hashlib.sha256(canonical(normalize_shape(shape)).encode('utf-8')).hexdigest()


def export_shapes(archive, world, environment, build):
    """Local-only bounded B2 input; counts cannot establish distinct-account coverage."""
    _require(type(world) is str and world and environment in ('MAKER', 'PUBLISHED')
             and type(build) is str and build)
    scope = canonical([world, environment])
    with archive.connect() as db:
        rows = db.execute('SELECT shape_hash,body FROM resilience_shapes WHERE scope=? AND build=? ORDER BY domain,shape_hash LIMIT 4097',
                          (scope, build)).fetchall()
    _require(len(rows) <= 4096)
    return [{'shapeHash': key, 'shape': normalize_shape(json.loads(body))} for key, body in rows]


def capture_shape(domain, payload, codec='RAW_JSON', bundle='LEGACY_KEY'):
    """Project already decoded memory; this function never reads account storage."""
    _require(domain in CONTRACT['domains'])
    spec = CONTRACT['domains'][domain]
    versions = CONTRACT['schemaVersions'][domain]
    state = {'incomplete': False, 'nodes': 0}
    rows = {}

    def visit(value, path, depth):
        if path not in spec or depth > CONTRACT['maxDepth'] or state['nodes'] >= CONTRACT['maxNodes']:
            state['incomplete'] = True
            return
        state['nodes'] += 1
        kind = ('missing' if value is None else 'boolean' if type(value) is bool else
                'number' if type(value) in (int, float) else 'string' if type(value) is str else
                'array' if type(value) is list else 'object' if type(value) is dict else 'unsupported')
        row = {'path': path, 'valueType': kind}
        if kind == 'array':
            row['lengthBucket'] = length_bucket(len(value))
        elif kind == 'object' and 'schemaVersion' in value:
            if _version(value['schemaVersion']):
                row['schemaVersion'] = int(value['schemaVersion'])
                if row['schemaVersion'] not in versions.get(path, []):
                    state['incomplete'] = True
            else:
                state['incomplete'] = True
        if path not in rows:
            if len(rows) >= CONTRACT['maxFields']:
                state['incomplete'] = True
                return
            rows[path] = row
        elif rows[path] != row:
            old = rows[path]
            if old['valueType'] != kind:
                old['valueType'] = 'mixed'
                state['incomplete'] = True
            if old.get('lengthBucket') != row.get('lengthBucket'):
                if kind == 'array' and old['valueType'] in ('array', 'mixed'):
                    old['lengthBucket'] = 'MIXED'
                else:
                    old.pop('lengthBucket', None)
            if old.get('schemaVersion') != row.get('schemaVersion'):
                old.pop('schemaVersion', None)
                state['incomplete'] = True
        if kind == 'array':
            if spec[path] != 'array':
                state['incomplete'] = True
            for child in value[:CONTRACT['maxContainerEntries']]:
                visit(child, path + '[*]', depth + 1)
            if len(value) > CONTRACT['maxContainerEntries']:
                state['incomplete'] = True
        elif kind == 'object':
            if spec[path] != 'object':
                state['incomplete'] = True
            for index, (key, child) in enumerate(value.items()):
                if index >= CONTRACT['maxContainerEntries']:
                    state['incomplete'] = True
                    break
                child_path = path + '.' + key if type(key) is str else ''
                if child_path not in spec:
                    child_path = path + '[*]'
                visit(child, child_path, depth + 1)
        elif kind == 'unsupported':
            state['incomplete'] = True

    visit(payload, '$', 0)
    schema = payload.get('schemaVersion') if type(payload) is dict else None
    if payload is not None and schema not in versions.get('$', []):
        state['incomplete'] = True
    if codec not in CONTRACT['codecs']:
        codec = 'UNKNOWN'
    if bundle not in CONTRACT['bundles']:
        bundle = 'UNKNOWN'
    safe = dict(shapeVersion=1, domain=domain, schemaVersion=int(schema) if _version(schema) else 0,
                codec=codec, bundle=bundle, fields=list(rows.values()),
                incomplete=state['incomplete'] or codec == 'UNKNOWN' or bundle == 'UNKNOWN')
    try:
        return normalize_shape(safe)
    except ValueError:
        # An oversized projection becomes an explicit unsupported shape, never raw data.
        safe['fields'] = [rows['$']]
        safe['incomplete'] = True
        return normalize_shape(safe)
