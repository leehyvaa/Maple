"""Copy a verified host-input snapshot without modifying the original project.

Concurrent unrelated edits make a long current-source probe correctly fail its
strict manifest guard. This tool retains that guard: it copies complete source
namespaces, proves equality against the original, and records subsequent original
drift separately. A frozen snapshot PASS is not silently relabelled current PASS.
No Git worktree/index/branch, operational DB, flags or deployment is changed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / 'AGENTS.md').is_file())
SNAPSHOT_BASE = ROOT / '.builder-work/db-credit-resume5'
TREES = ('RootDesk', 'Environment', 'Global', 'map', 'master', 'ui', 'schemas', 'tools')
ROOT_FILES = ('AGENTS.md', 'README.md', 'CLAUDE.md', '.gitignore', '.gitattributes', 'skills-lock.json')
SKIP_PARTS = {'__pycache__', 'node_modules', '.pytest_cache', '.git', '.cache'}
DOC_SUFFIXES = {'.md', '.json', '.jsonl', '.csv', '.txt', '.yaml', '.yml'}
MAX_FILES = 60000
MAX_BYTES = 1024 * 1024 * 1024


def discover(root: Path, *, enforce_bounds: bool = True) -> dict[str, Path]:
    paths = []
    for name in TREES:
        paths.extend(path for path in (root / name).rglob('*')
                     if path.is_file() and not SKIP_PARTS.intersection(path.relative_to(root).parts)
                     # Balance outputs exceed 2 GiB and are not DB host inputs.
                     # Preserve EVERY .py even there: the conservative producer
                     # namespace hashes them, and that contract must not change.
                     and (not path.relative_to(root).as_posix().startswith('tools/msw/balance/')
                          or path.suffix == '.py'))
    paths.extend(path for path in (root / 'Docs').rglob('*')
                 if path.is_file() and path.suffix.lower() in DOC_SUFFIXES
                 and 'ReviewEvidence' not in path.relative_to(root).parts
                 and not SKIP_PARTS.intersection(path.relative_to(root).parts))
    paths.extend(root / name for name in ROOT_FILES if (root / name).is_file())
    # Independently enumerate the exact conservative producer contract. Excluded
    # caches/artifacts must never accidentally narrow its .mlua/.csv/.py namespace.
    paths.extend((root / 'RootDesk').rglob('*.mlua'))
    paths.extend((root / 'RootDesk').rglob('*.csv'))
    paths.extend((root / 'tools/msw').rglob('*.py'))
    paths = list(set(paths))
    if enforce_bounds and (len(paths) > MAX_FILES or sum(path.stat().st_size for path in paths) > MAX_BYTES):
        raise ValueError('host snapshot exceeds explicit source-size bounds')
    result = {}
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('source path must stay inside the approved project')
        result[path.relative_to(root).as_posix()] = path
    return dict(sorted(result.items()))


def hashes(paths: dict[str, Path]) -> dict[str, str]:
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}


def write_new(path: Path, value: dict) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=True, indent=2, sort_keys=True)
        stream.write('\n')


def capture(name: str) -> dict:
    if not re.fullmatch(r'frozen_host\d{2}', name):
        raise ValueError('use a new frozen_hostNN snapshot name')
    destination = SNAPSHOT_BASE / name
    if destination.exists():
        raise ValueError('snapshot destination exists; never overwrite accepted inputs')
    destination.mkdir(parents=True)
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip()
    start = time.monotonic()
    copied: set[str] = set()
    history = []
    for attempt in range(1, 6):
        original = discover(ROOT)
        if copied - original.keys():
            raise ValueError('a source was deleted during capture; this partial snapshot is not accepted')
        for relative, source in original.items():
            target = destination / relative
            if not target.resolve().is_relative_to(destination.resolve()):
                raise ValueError('snapshot destination escaped its generated directory')
            data = source.read_bytes()
            if not target.exists() or hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(data).digest():
                target.parent.mkdir(parents=True, exist_ok=True)
                # Only files in this newly created, unaccepted snapshot can be updated.
                target.write_bytes(data)
            copied.add(relative)
        original_after = hashes(discover(ROOT))
        frozen = hashes(discover(destination))
        differences = sorted(key for key in original_after.keys() | frozen.keys()
                             if original_after.get(key) != frozen.get(key))
        history.append({'attempt': attempt, 'differentPathsAfterCopy': differences})
        if not differences:
            final_original = hashes(discover(ROOT))
            if final_original != original_after:
                continue
            final_head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
            if final_head != head:
                raise ValueError('HEAD changed during capture; this snapshot is not accepted')
            report = {'schemaVersion': 1, 'status': 'CAPTURED_EXACT_HOST_INPUTS',
                      'capturedAtUtc': dt.datetime.now(dt.timezone.utc).isoformat(),
                      'originalHead': head, 'originalBranch': branch,
                      'snapshotRelativePath': destination.relative_to(ROOT).as_posix(),
                      'sourceFileCount': len(frozen), 'elapsedSeconds': round(time.monotonic()-start, 3),
                      'allSelectedOriginalAndCopiedInputsEqual': True, 'captureAttempts': history,
                      'sourceHashes': frozen,
                      'producerManifestKind': 'ROOTDESK_MLUA_CSV_MSW_PY_V1',
                      'producerNamespaceNotNarrowed': True,
                      'selection': {'completeTrees': [tree for tree in TREES if tree != 'tools'],
                                    'tools': 'complete except non-Python balance artifacts; every MSW .py retained',
                                    'rootFiles': list(ROOT_FILES),
                                    'documentationSuffixes': sorted(DOC_SUFFIXES)},
                      'excluded': ['existing ReviewEvidence (avoid recursive copies)',
                                   'non-Python balance artifacts (not read or executed by DB host probes)',
                                   'Git metadata, caches, node_modules, Assets/SourceAssets/zip binaries'],
                      'notWholeRepositoryCopy': True, 'nativeExecuted': False,
                      'currentSourceAfterFutureEditsClaimedEqual': False,
                      'limitations': ['A completed run must separately show unchanged snapshot inputs.',
                                      'Compare original current hashes after execution; never hide later source drift.',
                                      'Git HEAD provenance is the original project; the snapshot has no new Git repository.']}
            write_new(HERE / (name + '_capture.json'), report)
            (destination / 'Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume5').mkdir(parents=True)
            print(json.dumps({key: report[key] for key in ('status', 'snapshotRelativePath', 'sourceFileCount',
                                                         'elapsedSeconds', 'originalHead')}))
            return report
    write_new(HERE / (name + '_capture_failed.json'), {'status': 'CAPTURE_FAILED', 'attempts': history})
    raise ValueError('source did not stabilize during bounded snapshot capture')


def compare(name: str, output: Path) -> dict:
    if not re.fullmatch(r'frozen_host\d{2}', name):
        raise ValueError('a recorded frozen_hostNN snapshot name is required')
    capture_file = HERE / (name + '_capture.json')
    recorded = json.loads(capture_file.read_text(encoding='utf-8'))
    snapshot = ROOT / recorded['snapshotRelativePath']
    if not snapshot.resolve().is_relative_to(SNAPSHOT_BASE.resolve()):
        raise ValueError('snapshot must stay inside this task\'s generated host-input directory')
    original, frozen = hashes(discover(ROOT)), hashes(discover(snapshot))
    captured = recorded['sourceHashes']
    drift = lambda value: sorted(key for key in captured.keys() | value.keys() if captured.get(key) != value.get(key))
    report = {'schemaVersion': 1, 'comparedAtUtc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'snapshotName': name, 'capturedOriginalHead': recorded['originalHead'],
              'snapshotChangedPaths': drift(frozen), 'originalChangedPathsSinceCapture': drift(original),
              'snapshotUnchanged': not drift(frozen), 'originalCurrentEqualsCapture': not drift(original),
              'nativeExecuted': False, 'operationalPassClaimed': False}
    if not output.resolve().is_relative_to(HERE.resolve()):
        raise ValueError('comparison output must stay in this evidence directory')
    write_new(output, report)
    print(json.dumps(report, sort_keys=True))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--inspect', action='store_true')
    mode.add_argument('--capture')
    mode.add_argument('--compare')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.inspect:
        source = discover(ROOT, enforce_bounds=False)
        print(json.dumps({'selectedFiles': len(source), 'selectedBytes': sum(p.stat().st_size for p in source.values()),
                          'completeTrees': [tree for tree in TREES if tree != 'tools'],
                          'toolsSelection': 'all except non-Python balance artifacts; full producer .py namespace retained',
                          'copiesCreated': False,
                          'byTree': {name: {'files': sum(key.startswith(name+'/') for key in source),
                                          'bytes': sum(path.stat().st_size for key,path in source.items()
                                                       if key.startswith(name+'/'))}
                                     for name in (*TREES, 'Docs')},
                          'mswSubtrees': {name: sum(path.stat().st_size for key,path in source.items()
                                                   if key.startswith('tools/msw/'+name+'/'))
                                          for name in sorted({key.split('/')[2] for key in source
                                                              if key.startswith('tools/msw/') and key.count('/')>2})}}))
    elif args.capture:
        capture(args.capture)
    else:
        if args.output is None:
            raise ValueError('--compare requires a new --output path')
        compare(args.compare, args.output)


if __name__ == '__main__':
    main()
