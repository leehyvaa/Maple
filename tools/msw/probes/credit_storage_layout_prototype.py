"""Host-only, executable storage candidates. No production writer is installed.

The account candidate uses a bounded replacement overlay on a ten-root baseline.
The record candidate stores sealed replay groups independently of state patches.
Both use the project's actual mLua codecs and verify decoded after-images.
"""
import argparse
import copy
import hashlib
import json
import math
import sys
import time
from types import SimpleNamespace
from pathlib import Path


def raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def credits(value):
    return max(1, math.ceil(len(value.encode('utf-8')) / 4000))


def field_patch(before, after):
    """Generic after-image patch for archive projection changes, without replay replacement heuristics."""
    if before == after:
        return [0]
    if isinstance(before, dict) and isinstance(after, dict):
        return [2, [[k, field_patch(before[k], v) if k in before else [1, v]]
                    for k, v in sorted(after.items()) if k not in before or before[k] != v],
                sorted(set(before) - set(after))]
    if isinstance(before, list) and isinstance(after, list):
        return [3, len(after), [[i + 1, field_patch(before[i], v) if i < len(before) else [1, v]]
                               for i, v in enumerate(after) if i >= len(before) or before[i] != v]]
    return [1, after]


class Codecs:
    def __init__(self, root):
        sys.path[:0] = [str(root / '.snapshot/python_deps'), str(root / 'tools/msw'),
                        str(root / 'tools/msw/probes')]
        import mlua_test_harness as harness
        harness.json = SimpleNamespace(loads=json.loads,
            dumps=lambda *v, **kw: json.dumps(*v, **(kw | {'sort_keys': True})))
        from credit_full_flow_probe import CodecMeter
        self.m = CodecMeter()
        self.lua = self.m.lua
        self.g = self.lua.globals()
        self.c = self.m.h.load_class('ExplorationJournalCodecLogic')
        self.j = self.m.h.load_class('ExplorationJournalStorageLogic')
        self.text = self.g._PersistenceTextKeyCodecLogic
        self.shape = self.g._PersistenceRecordShapeCodecLogic
        self.roundtrips = 0

    def lua_value(self, value):
        return self.g._HttpService.JSONDecode(None, raw(value))

    def plain(self, value):
        return json.loads(self.g._HttpService.JSONEncode(None, value))

    def encode(self, value, previous=None):
        packed = self.c.Pack(self.c, self.lua_value(value), previous)
        assert packed.ok, packed.code
        encoded = str(self.g._HttpService.JSONEncode(None, packed.packet))
        zipped = self.text.TryEncodePacked8191(self.text, encoded, self.j.PackedCodec)
        if zipped.ok and zipped.selected:
            encoded = str(zipped.value)
        decoded = self.j.DecodePacket(self.j, encoded, previous)
        assert decoded.ok, decoded.code
        # Canonical handles native empty-table representation; account lexical
        # leaves retain empty-array/object/null distinctions inside raw strings.
        assert self.c.Canonical(self.c, decoded.value).value == self.c.Canonical(self.c, self.lua_value(value)).value
        self.roundtrips += 1
        return encoded, packed.dictionary, decoded.value

    def diff(self, before, after):
        result = self.c.Diff(self.c, self.lua_value(before), self.lua_value(after))
        assert result.ok, result.code
        return self.plain(result.value)

    def apply(self, before, patch):
        result = self.c.Apply(self.c, self.lua_value(before), self.lua_value(patch))
        assert result.ok, result.code
        return self.plain(result.value)

    def lexical(self, source):
        tree = self.shape.ParseJson(self.shape, source)
        assert tree.ok, tree.code
        def compact(node):
            if node['kind'] == 0:
                return {'kind': 0, 'raw': node['raw']}
            if node['kind'] == 2:
                return {'kind': 2, 'fields': {row['key']: compact(row['value']) for row in node['items']}}
            return {'kind': 1, 'items': [compact(child) for child in node['items']]}
        return compact(self.plain(tree.root))

    def lexical_wire(self, tree):
        if tree['kind'] == 0:
            return tree['raw']
        if tree['kind'] == 2:
            return '{' + ','.join(k + ':' + self.lexical_wire(v) for k, v in sorted(tree['fields'].items())) + '}'
        return '[' + ','.join(self.lexical_wire(v) for v in tree['items']) + ']'

    def physical(self, logical):
        values = {k: self.m.encode(k, v) for k, v in logical.items()}
        layout = self.g._PersistenceAccountLayoutLogic
        state = self.lua_value({'confirmed': values, 'bundles': {'PlayerCore': True, 'QuestProgress': True}})
        result = layout.Prepare(layout, state, self.lua.table_from(values), self.lua.table_from(list(values)), False)
        assert result.ok, result.code
        return dict(result['values'].items())


def account_cycle(c, captured):
    dispatch = next(x for x in captured['collections'] if x['reason'] == 'AUTO_DISPATCH' and len(x['confirmedWire']) == 13)
    live = next(x['harness'] for x in captured['collections'] if x['reason'] == 'AUTO_SETTLEMENT')
    rows = [dispatch] + [x for x in captured['collections'] if x['harness'] == live and len(x['confirmedWire']) == 13]
    wire = dict(dispatch['confirmedWire'])
    logical = {k: c.m.decode(k, v) for k, v in wire.items()}
    base = {k: c.lexical(v) for k, v in logical.items()}
    baseline_physical = c.physical(logical)
    report = []
    for sequence, row in enumerate(rows, 1):
        assert all(json.loads(c.m.decode(k, wire[k])) == json.loads(c.m.decode(k, v)) for k, v in row['confirmedWire'].items()), 'disconnected capture'
        wire.update(row['result']['values'])
        logical = {k: c.m.decode(k, v) for k, v in wire.items()}
        state = {k: c.lexical(v) for k, v in logical.items()}
        patch = c.diff(base, state)
        envelope = {'schemaVersion': 1, 'kind': 'ACCOUNT_OVERLAY_PROTOTYPE_1',
                    'generation': 1, 'sequence': sequence,
                    'baseCore': baseline_physical['PlayerCore'], 'patch': patch}
        encoded, _, decoded = c.encode(envelope)
        restored = c.apply(base, c.plain(decoded)['patch'])
        assert all(c.lexical_wire(restored[k]) == c.lexical_wire(state[k]) for k in state)
        atomic = row['reason'] in ('AUTO_DISPATCH', 'AUTO_SETTLEMENT', 'AUTO_SETTLEMENT_ACK')
        # The original separate audit is still in the SAME native transaction.
        cost = 2 * (credits(encoded) + 1) if atomic else credits(encoded)
        report.append({'sequence': sequence, 'reason': row['reason'], 'bytes': len(encoded.encode('utf-8')),
                       'Set': cost, 'auditSetIncluded': 2 if atomic else 0,
                       'coldAccountGetDelta': credits(encoded) - credits(baseline_physical['PlayerCore']),
                       'exactLexicalAfterImage': True})
    final_physical = c.physical(logical)
    compact_wire, _, _ = c.encode({'schemaVersion': 1, 'kind': 'ACCOUNT_OVERLAY_PROTOTYPE_1',
                                  'generation': 2, 'sequence': 0, 'baseCore': final_physical['PlayerCore'], 'patch': [0]})
    # A compaction replaces all changed baseline roots and resets the overlay in
    # one transaction. Unchanged roots are omitted using confirmed byte equality.
    changed = {k: v for k, v in final_physical.items() if v != baseline_physical[k]}
    changed['PlayerCore'] = compact_wire
    compact_cost = 2 * (sum(credits(v) for v in changed.values()) + 1)
    return {'scope': 'EXACT_CONNECTED_FIRST_CYCLE_OVERLAY', 'rows': report,
            'currentAccountIncludingProgressSet': 30,
            'overlayBeforeCompactionSet': sum(x['Set'] for x in report),
            'compactionSet': compact_cost, 'compactionKeysIncludingAudit': len(changed) + 1,
            'overlayIncludingEndCompactionSet': sum(x['Set'] for x in report) + compact_cost,
            'logical13AfterImagesEqual': True, 'nativeBillingMeasured': False,
            'knownLimitations': ['The candidate still requires one common adapter for every account writer and reader.',
                                 'First-cycle savings alone do not prove bounded multi-cycle savings.']}


def verify_lexical_edges(c):
    """Future/unknown JSON fields must survive encoded patches without Lua scalar coercion."""
    pairs = [
        ('{"a":[],"o":{},"n":null,"flag":false}', '{"a":{},"o":[],"n":[null],"flag":true}'),
        ('{"large":9007199254740993,"decimal":1.2300e+03}',
         '{"large":9007199254740995,"decimal":-0.000e+00}'),
        ('{"future":{"remove":null,"keep":[]},"empty":{}}',
         '{"future":{"new":{"nested":[{},[],null]},"keep":[]}}'),
        ('{"escaped\\\"key":"a\\nb","unicode":"한글"}',
         '{"escaped\\\"key":"a\\nb","unicode":"다른값","new":null}'),
    ]
    for before, after in pairs:
        left, right = {'domain': c.lexical(before)}, {'domain': c.lexical(after)}
        patch = c.diff(left, right)
        _, _, decoded = c.encode({'patch': patch})
        restored = c.apply(left, c.plain(decoded)['patch'])
        assert c.lexical_wire(restored['domain']) == c.lexical_wire(right['domain'])
    # A deletion against a missing key is rejected by the shared strict decoder.
    bad = c.c.Apply(c.c, c.lua_value({'a': 1}), c.lua_value([2, [], ['absent']]))
    assert not bad.ok
    return {'encodedLexicalEdgeCases': len(pairs), 'malformedPatchRejected': True,
            'scope': 'codec-only; not a new account transaction failure test'}


def account_bounded(c, captured, *, byte_limit=16000, save_limit=16, append=False):
    dispatch = next(x for x in captured['collections'] if x['reason'] == 'AUTO_DISPATCH' and len(x['confirmedWire']) == 13)
    live = next(x['harness'] for x in captured['collections'] if x['reason'] == 'AUTO_SETTLEMENT')
    rows = [dispatch] + [x for x in captured['collections'] if x['harness'] == live and len(x['confirmedWire']) == 13]
    for continuation in captured.get('continuations', []):
        rows += [x for x in captured['collections'][continuation['collectionStart']:continuation['collectionEnd']]
                 if len(x['confirmedWire']) == 13]
    wire = dict(dispatch['confirmedWire'])
    logical = {k: c.m.decode(k, v) for k, v in wire.items()}
    state = {k: c.lexical(v) for k, v in logical.items()}
    base, baseline = copy.deepcopy(state), c.physical(logical)
    current_physical = dict(baseline)
    sequence, generation, parts, result, compactions = 0, 1, [], [], 0
    layout = c.g._PersistenceAccountLayoutLogic
    for row in rows:
        assert all(json.loads(c.m.decode(k, wire[k])) == json.loads(c.m.decode(k, v))
                   for k, v in row['confirmedWire'].items()), 'disconnected continuation'
        atomic = row['reason'] not in ('EXPLORATION_CHECKPOINT_SERIALIZED', 'AUTO_STEP', 'AUTO_ACK_REPLAY')
        mapped = layout.Prepare(layout, c.lua_value({'confirmed': wire, 'bundles': {'PlayerCore': True, 'QuestProgress': True}}),
                                c.lua.table_from(row['result']['values']), c.lua.table_from(list(row['result']['values'])), False)
        assert mapped.ok
        current_physical.update({str(k): str(v) for k, v in mapped['values'].items()})
        existing_cost = sum(credits(str(v)) for _, v in mapped['values'].items())
        if atomic:
            existing_cost = 2 * (existing_cost + 1)
        wire.update(row['result']['values'])
        logical = {k: c.m.decode(k, v) for k, v in wire.items()}
        current = {k: c.lexical(v) for k, v in logical.items()}
        sequence += 1
        patch = c.diff(state if append else base, current)
        chunk_cost = 0
        next_parts = list(parts)
        if append:
            packet = {'schemaVersion': 1, 'generation': generation, 'sequence': sequence, 'patch': patch}
            chunk, _, decoded = c.encode(packet)
            chunk_cost = credits(chunk)
            next_parts.append({'key': f'account-change:{generation:08d}:{sequence:08d}',
                               'bytes': len(chunk.encode('utf-8'))})
            envelope = {'schemaVersion': 1, 'kind': 'ACCOUNT_CHUNKS_PROTOTYPE_1', 'generation': generation,
                        'sequence': sequence, 'baseCore': baseline['PlayerCore'], 'parts': next_parts}
            restored = c.apply(state, c.plain(decoded)['patch'])
        else:
            envelope = {'schemaVersion': 1, 'kind': 'ACCOUNT_OVERLAY_PROTOTYPE_1', 'generation': generation,
                        'sequence': sequence, 'baseCore': baseline['PlayerCore'], 'patch': patch}
            restored = c.apply(base, patch)
        assert all(c.lexical_wire(restored[k]) == c.lexical_wire(current[k]) for k in current)
        encoded, _, decoded = c.encode(envelope)
        if not append:
            restored = c.apply(base, c.plain(decoded)['patch'])
            assert all(c.lexical_wire(restored[k]) == c.lexical_wire(current[k]) for k in current)
        stored_bytes = len(encoded.encode('utf-8')) + sum(p['bytes'] for p in next_parts)
        should_compact = stored_bytes > byte_limit or sequence >= save_limit
        old_parts = parts
        if should_compact:
            compacted = c.physical(logical)
            generation += 1
            sequence = 0
            new_head = {'schemaVersion': 1, 'kind': envelope['kind'], 'generation': generation,
                        'sequence': 0, 'baseCore': compacted['PlayerCore']}
            new_head['parts' if append else 'patch'] = [] if append else [0]
            encoded, _, _ = c.encode(new_head)
            writes = {k: v for k, v in compacted.items() if v != baseline[k]}
            writes['PlayerCore'] = encoded
            cost = 2 * (sum(credits(v) for v in writes.values()) + 1)
            assert len(writes) + 1 <= 20
            base, baseline, parts = copy.deepcopy(current), compacted, []
            compactions += 1
            # Compaction is chosen before any speculative append body is sent.
            chunk_cost = 0
        else:
            parts = next_parts
            cost = chunk_cost + (2 * (credits(encoded) + 1) if atomic else credits(encoded))
        cold_delta = (sum(credits(v) for k, v in baseline.items() if k != 'PlayerCore')
                      + credits(encoded) - sum(credits(v) for v in current_physical.values()))
        if append:
            cold_delta += sum(max(1, math.ceil(p['bytes'] / 4000)) for p in parts)
        result.append({'reason': row['reason'], 'currentSet': existing_cost, 'candidateSet': cost,
                       'compacted': should_compact, 'coldAccountGetDelta': cold_delta,
                       'deleteKeysAfterConfirmedCompaction': len(old_parts) if should_compact else 0,
                       'headBytes': len(encoded.encode('utf-8'))})
        state = current
    expected = (captured['continuations'][-1]['logical'] if captured.get('continuations')
                else captured['branches']['current']['logical'])
    assert set(logical) == set(expected)
    assert all(json.loads(logical[k]) == json.loads(expected[k]) for k in expected), 'final account capture gap'
    final = c.physical(logical)
    final_envelope = {'schemaVersion': 1, 'kind': 'ACCOUNT_CHUNKS_PROTOTYPE_1' if append else 'ACCOUNT_OVERLAY_PROTOTYPE_1',
                      'generation': generation + 1, 'sequence': 0, 'baseCore': final['PlayerCore']}
    final_envelope['parts' if append else 'patch'] = [] if append else [0]
    final_head, _, _ = c.encode(final_envelope)
    final_writes = {k: v for k, v in final.items() if v != baseline[k]}
    final_writes['PlayerCore'] = final_head
    final_cost = 2 * (sum(credits(v) for v in final_writes.values()) + 1) if sequence > 0 else 0
    current_cost, candidate_cost = sum(x['currentSet'] for x in result), sum(x['candidateSet'] for x in result)
    return {'scope': 'BOUNDED_CONTIGUOUS_ACCOUNT_INPUTS', 'mode': 'immutable-parts' if append else 'replacement-overlay',
            'byteLimit': byte_limit, 'saveLimit': save_limit, 'runs': 1 + len(captured.get('continuations', [])),
            'currentSet': current_cost, 'candidateSet': candidate_cost, 'compactionCount': compactions,
            'finalCompactionSet': final_cost, 'candidateIncludingFinalCompactionSet': candidate_cost + final_cost,
            'extraColdGetMaximum': max(x['coldAccountGetDelta'] for x in result),
            'deleteKeysDuringRun': sum(x['deleteKeysAfterConfirmedCompaction'] for x in result),
            'finalCompactionDeleteKeys': len(parts), 'rows': result,
            'allDecodedAfterImagesEqual': True, 'nativeLatencyMeasured': False}


def remove_replays(session):
    value = copy.deepcopy(session)
    run = value['run']
    replays = run.pop('autoBattleReplays', [])
    aliases = []
    for pid, party in run['parties'].items():
        if not isinstance(party, dict):
            continue
        last = party.get('lastCombatReplay')
        if last:
            for index, replay in enumerate(replays):
                if replay.get('partyId') == pid and replay.get('replay') == last:
                    del party['lastCombatReplay']
                    aliases.append([pid, index])
                    break
    return value, replays, aliases


def restore_replays(session, replays, aliases, had_replays):
    result = copy.deepcopy(session)
    if had_replays:
        result['run']['autoBattleReplays'] = copy.deepcopy(replays)
    for pid, index in aliases:
        result['run']['parties'][pid]['lastCombatReplay'] = copy.deepcopy(replays[index]['replay'])
    return result


def shared_records(c, captured, *, shared_dictionary):
    live = next(x['harness'] for x in captured['journals'] if x['referenceBefore'] is not None)
    sessions = [captured['journals'][0]] + [x for x in captured['journals'] if x['harness'] == live]
    archive = next(x['arguments'][0] for x in captured['archives'] if x['harness'] == live)
    previous = None
    dictionary = None
    fixed_dictionary = None
    blocks, groups, rows, chain = [], [], [], []
    archive_copy = copy.deepcopy(archive)
    frozen = sessions[0]['frozen']
    for index, row in enumerate(sessions):
        session, replays, aliases = remove_replays(row['session'])
        previous_count = sum(len(x['replays']) for x in groups)
        new = replays[previous_count:]
        if groups:
            assert [r for x in groups for r in x['replays']] == replays[:previous_count]
        new_cost = 0
        if new:
            group = {'schemaVersion': 1, 'jobId': session['jobId'], 'first': previous_count, 'replays': new}
            encoded, _, _ = c.encode(group, fixed_dictionary if shared_dictionary else None)
            blocks.append(encoded)
            groups.append(group)
            new_cost = credits(encoded)
        references = [{'key': f'checkpoint:{n:036d}:0001', 'count': len(group['replays']), 'first': group['first'],
                       'bytes': len(block.encode('utf-8'))} for n, (group, block) in enumerate(zip(groups, blocks))]
        state = {'dispatch': frozen, 'session': session, 'replays': references, 'lastReplayAliases': aliases,
                 'hadReplayArray': 'autoBattleReplays' in row['session']['run']}
        patch = [1, state] if previous is None else c.diff(previous, state)
        encoded, dictionary, decoded = c.encode(patch, dictionary)
        if index == 0:
            fixed_dictionary = dictionary
        restored = c.apply({} if previous is None else previous, c.plain(decoded))
        full = restore_replays(restored['session'], replays, restored['lastReplayAliases'], restored['hadReplayArray'])
        assert raw(full) == raw(row['session'])
        envelope = raw({'schemaVersion': 1, 'kind': 'EXPLORATION_JOURNAL_V1', 'jobId': session['jobId'],
                        'sequence': index, 'previousSequence': index - 1, 'base': index == 0, 'packet': encoded})
        chain.append(envelope)
        rows.append({'sequence': index, 'replayCount': len(replays), 'replayBlockSet': new_cost,
                     'stateBytes': len(envelope.encode('utf-8')), 'stateSet': credits(envelope),
                     'stateAndReplaySet': credits(envelope) + new_cost, 'exactSessionEqual': True})
        previous = state
    replays = [r for group in groups for r in group['replays']]
    archive_replays = archive_copy['replay'].pop('battleReplays')
    projection_patch = field_patch({'rows': replays}, {'rows': archive_replays})
    assert raw(c.apply({'rows': replays}, projection_patch)['rows']) == raw(archive_replays)
    aliases = []
    for pid, party in archive_copy['replay']['parties'].items():
        if not isinstance(party, dict):
            continue
        last = party.get('lastCombatReplay')
        if last:
            for index, replay in enumerate(archive_replays):
                if replay.get('partyId') == pid and replay.get('replay') == last:
                    del party['lastCombatReplay']
                    aliases.append([pid, index])
                    break
    archive_data = {'archive': archive_copy, 'replays': previous['replays'], 'lastReplayAliases': aliases,
                    'replayProjectionPatch': projection_patch}
    archive_wire, _, decoded = c.encode(archive_data)
    restored_archive = c.plain(decoded)['archive']
    projected = c.apply({'rows': replays}, c.plain(decoded)['replayProjectionPatch'])['rows']
    restored_archive['replay']['battleReplays'] = projected
    for pid, index in aliases:
        restored_archive['replay']['parties'][pid]['lastCombatReplay'] = projected[index]['replay']
    assert raw(restored_archive) == raw(archive)
    dependency_get = credits(chain[0]) if shared_dictionary else 0
    cold = 1 + credits(archive_wire) + sum(credits(x) for x in blocks) + dependency_get
    # PendingJobs' existing owner writes are retained. These are a lower bound:
    # final production wrappers, expanded owner references and any overflow can
    # only increase this model's costs, never strengthen a rejected candidate.
    return {'scope': 'SEALED_REPLAY_GROUPS_WITH_EXACT_REMAINING_STATE',
            'dictionary': 'initial immutable state dictionary' if shared_dictionary else 'independent per group',
            'rows': rows, 'replayGroupCount': len(groups), 'archiveMetadataBytes': len(archive_wire.encode('utf-8')),
            'newArchiveSetLowerBound': 1 + credits(archive_wire), 'coldArchiveGetLowerBound': cold,
            'currentColdArchiveGet': 12,
            'liveAndArchiveSetLowerBound': sum(x['stateAndReplaySet'] for x in rows) + 4 + 1 + credits(archive_wire),
            'currentLiveAndArchiveSet': 36,
            'exactSessionsAndArchiveEqual': True, 'ownerOverflowExcluded': True,
            'coldBatchRoundsLowerBound': 2, 'nativeLatencyMeasured': False,
            'requiredLiveTerminalCleanup': 'retain every archive-owned replay group and dictionary base',
            'expiryDeletionKeysLowerBound': len(blocks) + 2 + int(shared_dictionary)}


def shared_fixed(c, captured):
    """Share the exact frozen departure fields also consumed by completed detail."""
    live = next(x['harness'] for x in captured['journals'] if x['referenceBefore'] is not None)
    sessions = [captured['journals'][0]] + [x for x in captured['journals'] if x['harness'] == live]
    archive = copy.deepcopy(next(x['arguments'][0] for x in captured['archives'] if x['harness'] == live))
    original_archive = copy.deepcopy(archive)
    frozen = copy.deepcopy(sessions[0]['frozen'])
    mapping = {'combatants': 'partySnapshot', 'rivalRoster': 'rivalRoster', 'dungeonLayout': 'dungeonLayout',
               'equipmentSkillSummary': 'equipmentSkillSummary', 'environmentSnapshot': 'environmentSnapshot',
               'weeklySeed': 'weeklySeed', 'weeklyMutation': 'weeklyMutation',
               'consumableBuffSnapshot': 'consumableBuffSnapshot'}
    shared = {}
    for source, destination in mapping.items():
        assert frozen.get(source) == archive['detail'].get(destination)
        if source in frozen:
            shared[source] = frozen.pop(source)
            archive['detail'].pop(destination)
    frozen_wire, _, decoded = c.encode({'schemaVersion': 1, 'jobId': archive['explorationId'], 'frozen': shared})
    decoded_shared = c.plain(decoded)['frozen']
    assert raw(dict(frozen, **decoded_shared)) == raw(sessions[0]['frozen'])
    reference = {'key': 'checkpoint:00000000-0000-0000-0000-000000000001:0001',
                 'bytes': len(frozen_wire.encode('utf-8'))}
    rows, previous, dictionary = [], None, None
    for index, row in enumerate(sessions):
        state = {'dispatch': frozen, 'session': row['session'], 'frozenReference': reference}
        patch = [1, state] if previous is None else c.diff(previous, state)
        packet, dictionary, decoded = c.encode(patch, dictionary)
        decoded_state = c.apply(previous or {}, c.plain(decoded))
        assert raw(decoded_state['session']) == raw(row['session'])
        assert raw(dict(decoded_state['dispatch'], **decoded_shared)) == raw(sessions[0]['frozen'])
        envelope = raw({'schemaVersion': 1, 'kind': 'EXPLORATION_JOURNAL_V1', 'jobId': archive['explorationId'],
                        'sequence': index, 'previousSequence': index - 1, 'base': index == 0, 'packet': packet})
        rows.append({'sequence': index, 'stateBytes': len(envelope.encode('utf-8')), 'stateSet': credits(envelope)})
        previous = state
    archive_wire, _, decoded = c.encode({'schemaVersion': 1, 'archive': archive, 'frozenReference': reference})
    reconstructed = c.plain(decoded)['archive']
    for source, destination in mapping.items():
        if source in decoded_shared:
            reconstructed['detail'][destination] = decoded_shared[source]
    assert raw(reconstructed) == raw(original_archive)
    return {'scope': 'SHARED_FROZEN_FIELDS_WITH_UNCHANGED_REPLAY_JOURNAL', 'rows': rows,
            'frozenBytes': len(frozen_wire.encode('utf-8')), 'frozenSet': credits(frozen_wire),
            'newArchiveSetLowerBound': credits(archive_wire) + 1,
            'coldArchiveGetLowerBound': credits(archive_wire) + credits(frozen_wire) + 1,
            'currentColdArchiveGet': 12, 'currentLiveAndArchiveSet': 36,
            'liveAndArchiveSetLowerBound': sum(x['stateSet'] for x in rows) + credits(frozen_wire) + credits(archive_wire) + 1 + 4,
            'exactSessionsAndArchiveEqual': True, 'ownerOverflowExcluded': True, 'nativeLatencyMeasured': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    c = Codecs(args.root.resolve())
    captured = json.loads(args.capture.read_text(encoding='utf-8'))
    record_sets = [x['records'] for x in captured['branches'].values()]
    record_sets += [x['records'] for x in captured.get('continuations', [])]
    audit_bytes = [len(value.encode('utf-8')) for records in record_sets
                   for key, value in records.items() if key.startswith('opsjournal:')]
    assert audit_bytes and max(audit_bytes) <= 4000, 'audit credit assumption exceeded'
    started = time.perf_counter()
    lexical_edges = verify_lexical_edges(c)
    account = account_cycle(c, captured)
    bounded = [account_bounded(c, captured, byte_limit=limit, save_limit=16) for limit in (8000, 16000, 32000)]
    bounded.append(account_bounded(c, captured, save_limit=8, append=True))
    shared = [shared_records(c, captured, shared_dictionary=flag) for flag in (False, True)]
    shared.append(shared_fixed(c, captured))
    report = {'hostOnly': True, 'productWriterInstalled': False, 'account': account, 'boundedAccount': bounded, 'shared': shared,
               'lexicalEdges': lexical_edges,
              'maximumObservedAuditBytes': max(audit_bytes),
              'decodedPacketRoundtrips': c.roundtrips, 'seconds': time.perf_counter() - started,
              'captureSha256': hashlib.sha256(args.capture.read_bytes()).hexdigest()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print(json.dumps({'account': account, 'boundedAccount': [{k: v for k, v in x.items() if k != 'rows'} for x in bounded],
                      'shared': [{k: v for k, v in x.items() if k != 'rows'} for x in shared],
                      'roundtrips': c.roundtrips}, ensure_ascii=False))


if __name__ == '__main__':
    main()
