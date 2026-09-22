"""Record this review's bounded checks and preserve the initial working tree."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
sys.stderr.reconfigure(encoding='utf-8', errors='backslashreplace')

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
EDITED = (
    'tools/msw/liveops/analytics_store.py',
    'tools/msw/liveops/analytics_metrics.py',
    'tools/msw/liveops/verify_analytics.py',
    'tools/msw/liveops/README.md',
)
SOURCES = EDITED + ('tools/msw/liveops/tests/test_analytics_collection_economy_regression.py',)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()


def digest(name):
    path = ROOT / name
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def record(value):
    (OUT / 'final-verification.json').write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


baseline = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
report = {'head_before': git('rev-parse', 'HEAD'), 'sources_before': {p: digest(p) for p in SOURCES}, 'runs': []}
commands = (
    [sys.executable, '-B', 'tools/msw/liveops/verify_analytics.py', '--suite', 'core'],
    ['node', '--check', 'tools/msw/liveops/app.js'],
    ['node', 'tools/msw/architecture_contract_regression.cjs'],
    ['git', 'diff', '--check'],
)
for command in commands:
    start = time.time()
    result = subprocess.run(command, cwd=ROOT, text=True, encoding='utf-8', errors='replace', capture_output=True,
                            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    run = {'command': command, 'exit': result.returncode, 'seconds': round(time.time() - start, 3),
           'stdout': result.stdout, 'stderr': result.stderr}
    report['runs'].append(run)
    record(report)
    print(json.dumps({'command': command, 'exit': run['exit'], 'seconds': run['seconds']}), flush=True)
    if command[0] != 'git':
        print(result.stdout + result.stderr, flush=True)

report['head_after'] = git('rev-parse', 'HEAD')
report['index_diff_after'] = git('diff', '--cached', '--binary')
report['sources_after'] = {p: digest(p) for p in SOURCES}
report['sources_unchanged_during_verification'] = report['sources_before'] == report['sources_after']
report['baseline_unchanged_outside_edits'] = [
    p for p, before in baseline['files'].items() if p not in EDITED and digest(p) == before
]
report['unexpected_baseline_changes'] = [
    p for p, before in baseline['files'].items() if p not in EDITED and digest(p) != before
]
report['head_and_index_preserved'] = (
    report['head_before'] == report['head_after'] == baseline['head']
    and report['index_diff_after'] == baseline['indexDiff'].strip()
)
record(report)
ok = (all(r['exit'] == 0 for r in report['runs'])
      and report['sources_unchanged_during_verification']
      and not report['unexpected_baseline_changes']
      and report['head_and_index_preserved'])
print(json.dumps({'ok': ok, 'baseline_paths_preserved': len(report['baseline_unchanged_outside_edits']),
                  'unexpected_changes': report['unexpected_baseline_changes'],
                  'head_and_index_preserved': report['head_and_index_preserved']}), flush=True)
sys.exit(0 if ok else 1)
