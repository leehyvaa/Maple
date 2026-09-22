"""Read-only source/Git checks for this review; writes only its evidence JSON."""
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path


EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[4]
OWN = {
    'tools/msw/liveops/analytics_metrics.py',
    'tools/msw/liveops/app.js',
    'tools/msw/liveops/verify_analytics.py',
    'tools/msw/liveops/README.md',
    'tools/msw/liveops/tests/test_analytics_query_regression.py',
}


def digest(name):
    path = ROOT / name
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def git(*args):
    result = subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                            text=True, encoding='utf-8', errors='replace', timeout=30)
    return {'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}


if __name__ == '__main__':
    baseline = json.loads((EVIDENCE / 'baseline.json').read_text(encoding='utf-8'))
    changes = [name for name, before in baseline['files'].items()
               if name not in OWN and digest(name) != before]
    head = git('rev-parse', 'HEAD')
    index = git('diff', '--cached', '--binary')
    check = git('diff', '--check')
    record = {
        'checked_at': datetime.now().astimezone().isoformat(),
        'head': head, 'index': index, 'diff_check': check,
        'status': git('status', '--porcelain=v1', '-uall'),
        'existing_changes_outside_review': changes,
        'own_hashes': {name: digest(name) for name in sorted(OWN)},
        'head_unchanged': head['stdout'].strip() == baseline['head'],
        'index_unchanged': index['stdout'] == baseline['index_diff'],
        'product_diff': git('diff', '--', 'tools/msw/liveops/analytics_metrics.py',
                            'tools/msw/liveops/app.js'),
    }
    (EVIDENCE / 'final-state.json').write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: record[key] for key in (
        'existing_changes_outside_review', 'head_unchanged', 'index_unchanged')}, ensure_ascii=False))
    print('DIFF_CHECK_EXIT', check['exit_code'])
    raise SystemExit(0 if not changes and record['head_unchanged'] and
                     record['index_unchanged'] and check['exit_code'] == 0 else 1)
