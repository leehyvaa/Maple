"""Offline checkpoint reachability review; never issues or authorizes a DB deletion.

Input is ONE account's exported logical roots, auxiliary manifests and decoded
checkpoint bodies. A complete/quiescent export is an external assertion, not a
fact this tool can prove. Missing roots, bodies, chunks or ambiguous reference
text withhold all candidates. In-flight/uncertain/read pins are additional roots.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
PREFIX = 'exploration-checkpoint:'
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORDS = 10000
MAX_NODES = 1000000
MAX_DEPTH = 64


def required_domains() -> set[str]:
    path = ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv'
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return {row['domainKey'] for row in csv.DictReader(stream) if row['enabled'] == 'true'}


def reference(value: Any) -> tuple[str, int, int]:
    if not isinstance(value, dict) or set(value) != {'prefix', 'count', 'bytes'}:
        raise ValueError('reference must be an exact prefix/count/bytes object')
    prefix, count, size = value.get('prefix'), value.get('count'), value.get('bytes')
    if not isinstance(prefix, str) or not prefix.startswith(PREFIX) or len(prefix.encode('utf-8')) > 98:
        raise ValueError('invalid checkpoint namespace or key length')
    if type(count) is not int or not 1 <= count <= 8:
        raise ValueError('invalid checkpoint chunk count')
    if type(size) is not int or not 1 <= size <= count * 280000:
        raise ValueError('invalid checkpoint byte count')
    return prefix, count, size


def scan_inventory(document: Any) -> dict:
    """Return review candidates only after conservative traversal of supplied evidence."""
    errors: list[dict] = []
    blockers: list[str] = []
    records: dict[str, dict] = {}
    reachable: set[str] = set()
    queue: list[str] = []
    visited_nodes = 0

    def problem(code: str, where: str) -> None:
        if len(errors) < 100:
            errors.append({'code': code, 'location': where})

    if (not isinstance(document, dict) or type(document.get('schemaVersion')) is not int
            or document['schemaVersion'] != 1):
        raise ValueError('expected checkpoint inventory schemaVersion 1')
    roots = document.get('roots')
    inventory = document.get('checkpoints')
    extra = document.get('auxiliaryRoots', [])
    pins = document.get('protectedReferences', [])
    if not isinstance(roots, dict) or not isinstance(inventory, list) or len(inventory) > MAX_RECORDS:
        raise ValueError('bounded roots object and checkpoint list required')
    if not isinstance(extra, list) or not isinstance(pins, list) or len(extra) + len(pins) > MAX_RECORDS:
        raise ValueError('bounded auxiliary roots and protected references required')
    expected = required_domains()
    if not expected or set(roots) != expected or any(not isinstance(value, dict) for value in roots.values()):
        blockers.append('ALL_REGISTERED_LOGICAL_ROOTS_REQUIRED')
    for field in ('inventoryComplete', 'auxiliaryReferenceCoverageComplete', 'writersAndReadersQuiescent'):
        if document.get(field) is not True:
            blockers.append(field.upper() + '_NOT_CONFIRMED')
    exported_get_credits = 0
    for index, entry in enumerate(inventory):
        try:
            if not isinstance(entry, dict):
                raise ValueError('invalid entry')
            prefix, count, size = reference(entry.get('reference'))
            chunks = entry.get('storedChunkBytes')
            if (not isinstance(chunks, list) or len(chunks) != count
                    or any(type(n) is not int or not 1 <= n <= 280000 for n in chunks)
                    or sum(chunks) != size or not isinstance(entry.get('value'), dict)):
                raise ValueError('incomplete or invalid decoded body/chunks')
            if prefix in records:
                raise ValueError('duplicate checkpoint prefix')
            records[prefix] = entry
            exported_get_credits += sum((n + 3999) // 4000 for n in chunks)
        except (ValueError, UnicodeError):
            problem('INVALID_INVENTORY_ENTRY', f'checkpoints[{index}]')

    def protect(value: Any, where: str) -> None:
        try:
            prefix, count, size = reference(value)
        except (ValueError, UnicodeError):
            problem('INVALID_REFERENCE', where)
            return
        entry = records.get(prefix)
        if entry is None:
            problem('REFERENCED_BODY_MISSING', where)
            return
        if reference(entry['reference']) != (prefix, count, size):
            problem('REFERENCE_METADATA_MISMATCH', where)
            return
        if prefix not in reachable:
            reachable.add(prefix)
            queue.append(prefix)

    def walk(value: Any, where: str, depth: int = 0) -> None:
        nonlocal visited_nodes
        visited_nodes += 1
        if visited_nodes > MAX_NODES or depth > MAX_DEPTH:
            problem('TRAVERSAL_LIMIT', where)
            return
        if isinstance(value, dict):
            prefix = value.get('prefix')
            if isinstance(prefix, str) and prefix.startswith(PREFIX):
                protect(value, where)
                return
            for key, child in value.items():
                if key in ('liveCheckpoint', 'battleReplayCheckpoint', 'detailCheckpoint') and child is not None:
                    protect(child, where + '.' + key)
                elif key == 'battleReplaySegments' and child is not None:
                    total = value.get('savedBattleReplayCount')
                    if (not isinstance(child, list) or not 1 <= len(child) <= 7
                            or type(total) is not int or total < 2 or value.get('battleReplayCheckpoint') is None):
                        problem('INVALID_REPLAY_MANIFEST', where + '.' + key)
                    else:
                        first = 1
                        segment_prefixes: set[str] = set()
                        chunk_count = 0
                        for index, segment in enumerate(child):
                            location = f'{where}.{key}[{index}]'
                            if (not isinstance(segment, dict) or type(segment.get('firstReplayIndex')) is not int
                                    or segment['firstReplayIndex'] != first
                                    or type(segment.get('replayCount')) is not int or segment['replayCount'] < 1):
                                problem('INVALID_REPLAY_MANIFEST', location)
                                continue
                            first += segment['replayCount']
                            protect(segment.get('reference'), location + '.reference')
                            try:
                                prefix, count, _ = reference(segment.get('reference'))
                                if prefix in segment_prefixes:
                                    problem('INVALID_REPLAY_MANIFEST', location)
                                segment_prefixes.add(prefix)
                                chunk_count += count
                            except (ValueError, UnicodeError):
                                problem('INVALID_REPLAY_MANIFEST', location)
                        try:
                            tail_prefix, count, _ = reference(value['battleReplayCheckpoint'])
                            if first > total or chunk_count + count > 8 or tail_prefix in segment_prefixes:
                                problem('INVALID_REPLAY_MANIFEST', where + '.' + key)
                        except (ValueError, UnicodeError):
                            problem('INVALID_REPLAY_MANIFEST', where + '.' + key)
                else:
                    walk(child, where + '.' + str(key), depth + 1)
                if visited_nodes > MAX_NODES:
                    break
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f'{where}[{index}]', depth + 1)
                if visited_nodes > MAX_NODES:
                    break
        elif isinstance(value, str) and PREFIX in value:
            # An embedded encoded manifest is not safely equivalent to a fully decoded root.
            problem('UNDECODED_REFERENCE_TEXT', where)

    for key, value in roots.items():
        walk(value, 'roots.' + key)
    for index, value in enumerate(extra):
        walk(value, f'auxiliaryRoots[{index}]')
    for index, value in enumerate(pins):
        protect(value, f'protectedReferences[{index}]')
    position = 0
    while position < len(queue) and visited_nodes <= MAX_NODES:
        prefix = queue[position]
        walk(records[prefix]['value'], f'checkpoint[{position}]')
        position += 1
    candidates = sorted(set(records) - reachable) if not errors and not blockers else []
    candidate_keys = sum(records[key]['reference']['count'] for key in candidates)
    return {
        'schemaVersion': 1, 'ok': not errors, 'mode': 'OFFLINE_REVIEW_ONLY',
        'deletionAuthorized': False, 'nativeIoExecuted': False,
        'coverageAssertionsVerifiedByTool': False,
        'registeredRootCount': len(expected), 'exportedCheckpointCount': len(records),
        'reachableCheckpointCount': len(reachable), 'visitedLogicalNodes': visited_nodes,
        'reviewCandidatePrefixes': candidates, 'reviewCandidateChunkCount': candidate_keys,
        'blockers': blockers, 'errors': errors,
        'costModel': {
            'additionalIoByThisTool': 0,
            'oneReadOfExportedChunksGetCredits': exported_get_credits,
            'candidateDeleteCreditsConservativePerKey': candidate_keys,
            'rootAndAuxiliaryReadCredits': None, 'discoveryListCredits': None,
        },
        'limitations': [
            'Input must describe one account and include all registered roots plus every auxiliary manifest reachable from history/archive keys.',
            'Complete export, ownership, quiescence and native late-write completion are NOT proven by the supplied booleans.',
            'Prepared writes, uncertain commits and reads must be pinned; age or absent current pointer alone is never deletion authority.',
            'Candidates require fresh authoritative reconciliation in an approved maintenance window; this tool has no apply/delete mode.',
            'Costs model exported chunk values only; root/manifest reads, listing pages, retries and native BatchDelete billing require separate measurement.',
        ],
    }


def unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    source = args.input.resolve()
    if not source.is_relative_to(ROOT):
        raise ValueError('input must stay inside the project')
    with source.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('input exceeds 16 MiB')
    document = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite JSON')))
    report = scan_inventory(document)
    report['inputSha256'] = hashlib.sha256(raw).hexdigest()
    if args.output:
        target = args.output.resolve()
        if not target.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence'):
            raise ValueError('output must be a new evidence file')
        with target.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=True))
    if report['errors'] or report['blockers']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
