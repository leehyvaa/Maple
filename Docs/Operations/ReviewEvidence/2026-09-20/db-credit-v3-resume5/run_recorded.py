"""Record one current-workspace verification command without overwriting evidence.

Usage: python -B <this-file> unique_name <executable> [args...]
Commands are executed directly, without a shell. No game/production DB is accessed
by this recorder. The invoked command is responsible for its own stated scope.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / 'AGENTS.md').is_file())


def manifest() -> dict[str, str]:
    included = set()
    for directory, extensions in (
        ('RootDesk', {'.mlua', '.csv', '.codeblock'}),
        ('tools/msw', {'.py', '.cjs', '.json', '.csv'}),
        ('ui', {'.ui'}),
    ):
        for path in (ROOT / directory).rglob('*'):
            if path.is_file() and path.suffix in extensions and '__pycache__' not in path.parts:
                included.add(path)
    for relative in ('AGENTS.md', 'Docs/Architecture_Guide.md', 'Docs/GameDesignDocument.md',
                     'Docs/StateMachine_Matrix.md', 'tools/msw/tests/README.md',
                     'Docs/Operations/MSW_Responsibility_Boundary.md'):
        included.add(ROOT / relative)
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(included)}


def write_new(path: Path, value: object) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write('\n')


def main() -> int:
    if len(sys.argv) < 3 or re.fullmatch(r'[a-z0-9_]{1,80}', sys.argv[1]) is None:
        raise SystemExit('unique lowercase name and command required')
    name, command = sys.argv[1], sys.argv[2:]
    log_path, result_path = HERE / (name + '.log'), HERE / (name + '_result.json')
    before_path = HERE / (name + '_inputs.json')
    if any(path.exists() for path in (log_path, result_path, before_path)):
        raise SystemExit('evidence name already exists; choose a new run name')
    before = manifest()
    write_new(before_path, before)
    started_at = dt.datetime.now(dt.timezone.utc).isoformat()
    started = time.monotonic()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    error = None
    with log_path.open('x', encoding='utf-8') as stream:
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, check=False)
            exit_code = result.returncode
        except OSError as exc:
            exit_code, error = 127, str(exc)
            stream.write(error + '\n')
    after = manifest()
    changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
    report = {
        'command': command, 'cwd': str(ROOT), 'startedAtUtc': started_at,
        'finishedAtUtc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'elapsedSeconds': round(time.monotonic() - started, 3),
        'exitCode': exit_code, 'launcherError': error,
        'unchangedInputsDuringRun': not changed, 'changedInputs': changed,
        'inputCountBefore': len(before), 'inputCountAfter': len(after),
        'inputManifest': before_path.name,
        'log': log_path.name, 'logSha256': hashlib.sha256(log_path.read_bytes()).hexdigest(),
        'manifestScope': 'RootDesk mlua/csv/codeblock; tools/msw py/cjs/json/csv; ui ui; '
                         'AGENTS, architecture/GDD/state matrix, test README, MSW responsibility boundary',
        'nativeExecutedByRecorder': False,
    }
    write_new(result_path, report)
    print(json.dumps({key: report[key] for key in ('exitCode', 'elapsedSeconds', 'unchangedInputsDuringRun',
                                                  'changedInputs', 'log')}, ensure_ascii=False))
    return exit_code if exit_code else (2 if changed else 0)


if __name__ == '__main__':
    raise SystemExit(main())
