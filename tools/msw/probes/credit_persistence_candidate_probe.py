"""Lossless base/after-image and resolved replay row feasibility, host only.

The authored current ActiveRun codec measures final strings. Candidate schemas
are experiments, not enabled writers; base/compaction and external records must
be charged separately. Fixture input comes from the connected lifecycle probe.
"""
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from credit_persistence_representation_probe import raw, size
from credit_full_flow_probe import CodecMeter


def same(left, right):
    """JSON equality that does not confuse bool with int (False != 0)."""
    if type(left) is not type(right):
        return type(left) in (int, float) and type(right) in (int, float) and left == right
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def delta(before, after):
    """Bounded caller data: after-images only, never replay a gameplay operation."""
    if same(before, after):
        return [0]
    replace = [1, after]
    if isinstance(before, dict) and isinstance(after, dict):
        changed = {k: delta(before[k], v) if k in before else [1, v]
                   for k, v in after.items() if k not in before or not same(before[k], v)}
        patch = [2, changed, sorted(before.keys() - after.keys())]
    elif isinstance(before, list) and isinstance(after, list):
        changed = {str(i): delta(before[i], v) if i < len(before) else [1, v]
                   for i, v in enumerate(after) if i >= len(before) or not same(before[i], v)}
        patch = [3, len(after), changed]
    else:
        return replace
    return patch if size(patch) < size(replace) else replace


def restore(before, patch):
    if patch[0] == 0:
        return copy.deepcopy(before)
    if patch[0] == 1:
        return copy.deepcopy(patch[1])
    if patch[0] == 2:
        result = copy.deepcopy(before)
        for key in patch[2]:
            del result[key]
        for key, child in patch[1].items():
            result[key] = restore(result.get(key), child)
        return result
    assert patch[0] == 3
    result = copy.deepcopy(before[:patch[1]])
    result.extend([None] * (patch[1] - len(result)))
    for index, child in patch[2].items():
        result[int(index)] = restore(result[int(index)], child)
    return result


def row_pack(value):
    """Template each homogeneous object row without changing resolved cue values."""
    if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
        templates, lookup, rows = [], {}, []
        for item in value:
            keys = tuple(sorted(item))
            if keys not in lookup:
                lookup[keys] = len(templates)
                templates.append(list(keys))
            rows.append([lookup[keys], *[row_pack(item[k]) for k in keys]])
        return {'$rows': [templates, rows]}
    if isinstance(value, dict):
        assert '$rows' not in value, 'reserved shape in prototype fixture'
        return {k: row_pack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [row_pack(v) for v in value]
    return value


def row_restore(value):
    if isinstance(value, dict) and '$rows' in value:
        templates, rows = value['$rows']
        return [{k: row_restore(v) for k, v in zip(templates[row[0]], row[1:])} for row in rows]
    if isinstance(value, dict):
        return {k: row_restore(v) for k, v in value.items()}
    if isinstance(value, list):
        return [row_restore(v) for v in value]
    return value


def cue_pack(value):
    """Resolved cues as actor/type templates plus exact changed column values."""
    if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
        templates, lookup, rows = [], {}, []
        for item in value:
            keys = tuple(sorted(item))
            identity = (keys, str(item.get('type', '')), str(item.get('unitId', '')))
            if identity not in lookup:
                lookup[identity] = len(templates)
                templates.append([list(keys), [cue_pack(item[k]) for k in keys]])
            index = lookup[identity]
            base_values = templates[index][1]
            changed = {str(i): cue_pack(item[k]) for i, k in enumerate(keys)
                       if not same(cue_restore(base_values[i]), item[k])}
            rows.append([index, changed])
        return {'$cues': [templates, rows]}
    if isinstance(value, dict):
        assert '$cues' not in value
        return {k: cue_pack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [cue_pack(v) for v in value]
    return value


def cue_restore(value):
    if isinstance(value, dict) and '$cues' in value:
        templates, rows = value['$cues']
        result = []
        for index, changed in rows:
            keys, fields = templates[index]
            result.append({key: cue_restore(changed.get(str(i), fields[i])) for i, key in enumerate(keys)})
        return result
    if isinstance(value, dict):
        return {k: cue_restore(v) for k, v in value.items()}
    if isinstance(value, list):
        return [cue_restore(v) for v in value]
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text(encoding='utf-8'))
    meter = CodecMeter(active_run_packed_8191=True)

    def encoded(value):
        wire = meter.encode('ActiveRun', raw(value))
        assert same(json.loads(meter.decode('ActiveRun', wire)), value)
        return {'bytes': len(wire.encode('utf-8')), 'Set': max(1, math.ceil(len(wire.encode('utf-8')) / 4000))}

    initial = fixture['samples'][0]
    job = next(v for v in json.loads(initial['pendingRaw'])['jobs'].values()
               if isinstance(v, dict) and 'liveCheckpoint' in v)
    ref = job['liveCheckpoint']
    wire = ref.get('body')
    if wire is None:
        wire = ''.join(initial['records'][ref['prefix'] + ':' + str(i)] for i in range(1, ref['count'] + 1))
    base = json.loads(meter.decode('ActiveRun', wire))
    checkpoints = []
    for sample in fixture['samples'][1:]:
        body = next(iter(sample['bodies'].values()))
        patch = delta(base, body)
        assert same(restore(base, patch), body)
        envelope = {'schemaVersion': 1, 'kind': 'RUN_CHECKPOINT_CANDIDATE_1',
                    'base': ref, 'jobId': body['jobId'], 'delta': patch}
        checkpoints.append({'seconds': sample['seconds'], 'original': encoded(body),
                            'afterImage': encoded(envelope), 'logicalEqual': True})

    account = fixture['settlementPayloads']
    before = {k: json.loads(v) for k, v in account['before'].items()}
    after = {k: json.loads(v) for k, v in account['afterClaim'].items()}
    patch = delta(before, after)
    assert same(restore(before, patch), after)
    base_refs = {k: 'account-base:00000000-0000-0000-0000-000000000000:' + k for k in before}
    head = {'schemaVersion': 1, 'kind': 'ACCOUNT_HEAD_CANDIDATE_1', 'revision': 124,
            'base': base_refs, 'afterImages': patch}
    head_row = encoded(head)
    head_row['atomicWithOneSmallAuditRecordSet'] = 2 * (head_row['Set'] + 1)

    record_rows = []
    seen = set()
    for sample in fixture['samples']:
        for key, stored in sample['records'].items():
            if not key.startswith('exploration-checkpoint:') or stored in seen:
                continue
            seen.add(stored)
            logical = json.loads(meter.decode('ActiveRun', stored))
            compact = row_pack(logical)
            cues = cue_pack(logical)
            assert same(row_restore(compact), logical)
            assert same(cue_restore(cues), logical)
            record_rows.append({'kind': logical.get('kind', 'SESSION' if 'run' in logical else 'REPLAYS'),
                                'observedStoredBytes': len(stored.encode('utf-8')),
                                'original': encoded(logical), 'rows': encoded(compact),
                                'actorCueTemplates': encoded(cues), 'logicalEqual': True})
    active_records = [r for r in record_rows if r['kind'] not in ('SESSION', 'EXPLORATION_FIXED_RUN_V1')]
    checkpoint_set = sum(r['afterImage']['Set'] for r in checkpoints)
    record_set = sum(min(r['original']['Set'], r['rows']['Set'], r['actorCueTemplates']['Set'])
                     for r in active_records)
    seconds = max(row['seconds'] for row in fixture['samples'])
    optimistic_rate = (checkpoint_set + record_set) * 60 / seconds
    output = {'scope': 'LOSSLESS_HOST_CANDIDATES_ONLY', 'productionWriterChanged': False,
              'fixtureSha256': hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
              'candidateSourceHashes': {str(path.relative_to(Path(__file__).resolve().parents[3])):
                  hashlib.sha256(path.read_bytes()).hexdigest() for path in [Path(__file__).resolve(),
                      Path(__file__).resolve().parents[3] / 'RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua',
                      Path(__file__).resolve().parents[3] / 'RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua']},
              'nativeBillingMeasured': False, 'checkpoints': checkpoints, 'claimHead': head_row,
              'records': record_rows,
              'candidateGate': {'checkpointBodySet': checkpoint_set, 'bestOfCandidateRecordSet': record_set,
                  'seconds': seconds, 'optimisticActiveSetPerMinute': optimistic_rate,
                  'passes10BeforeBoundaryAndCompaction': optimistic_rate <= 10,
                  'passes8BeforeBoundaryAndCompaction': optimistic_rate <= 8,
                  'allCheckpointBodiesAtMost4000Bytes': all(r['afterImage']['bytes'] <= 4000 for r in checkpoints),
                  'meaning': 'Optimistic subtotal for these candidates, not a universal lower bound or a complete path price'},
              'notIncludedInCandidateTotals': ['owner envelopes', 'base writes and compaction',
                  'archive publication', 'retention cleanup', 'native timing and failures/retries']}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)
    print(raw(output))


if __name__ == '__main__':
    main()
