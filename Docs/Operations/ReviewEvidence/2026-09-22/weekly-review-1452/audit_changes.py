"""Record this review's changes separately from pre-existing/concurrent work."""
import ast
import datetime
import difflib
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OWNED = [
    'tools/msw/liveops/analytics_store.py',
    'tools/msw/liveops/analytics_export.py',
    'tools/msw/liveops/verify_analytics.py',
    'tools/msw/liveops/README.md',
    'tools/msw/liveops/tests/test_analytics_dataset_identity_regression.py',
    'tools/msw/liveops/tests/test_analytics_export_streaming_regression.py',
    'tools/msw/tests/ui/live_auto_replay_ui_regression.py',
]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def functions(text):
    return {node.name: ast.dump(node, include_attributes=False)
            for node in ast.walk(ast.parse(text)) if isinstance(node, ast.FunctionDef)}


def main():
    baseline = json.loads((HERE / 'baseline.json').read_text(encoding='utf-8'))
    changes = []
    diff = []
    for name in OWNED:
        path = ROOT / name
        before_path = HERE / 'before' / name
        if before_path.is_file():
            before = before_path.read_text(encoding='utf-8')
            provenance = str(before_path.relative_to(HERE))
        elif name == 'tools/msw/tests/ui/live_auto_replay_ui_regression.py':
            before_path = HERE / 'worker1/live_auto_replay_ui_regression.before.py'
            before = before_path.read_text(encoding='utf-8')
            provenance = str(before_path.relative_to(HERE))
        elif name == 'tools/msw/liveops/analytics_export.py':
            before = git('show', baseline['head'] + ':' + name).decode('utf-8')
            provenance = baseline['head'] + ':' + name
        else:
            before = ''
            provenance = 'new file in this review'
        after = path.read_text(encoding='utf-8')
        diff.extend(difflib.unified_diff(before.splitlines(keepends=True),
                                        after.splitlines(keepends=True),
                                        fromfile='a/' + name, tofile='b/' + name))
        changes.append({'path': name, 'sha256': digest(path), 'before_provenance': provenance,
                        'changed_from_before': before != after})
    before_store = (HERE / 'before/tools/msw/liveops/analytics_store.py').read_text(encoding='utf-8')
    after_store = (ROOT / 'tools/msw/liveops/analytics_store.py').read_text(encoding='utf-8')
    old_functions, new_functions = functions(before_store), functions(after_store)
    changed_functions = sorted(name for name in old_functions.keys() | new_functions.keys()
                               if old_functions.get(name) != new_functions.get(name))
    unowned_changes = []
    unowned_unchanged = []
    for row in baseline['status']:
        name = row['path']
        if name in OWNED or row['sha256'] is None:
            continue
        current = digest(ROOT / name)
        if current == row['sha256']:
            unowned_unchanged.append(name)
        else:
            unowned_changes.append({'path': name, 'before': row['sha256'], 'after': current})
    area_changes = [name for name, old in baseline['reviewed_area_start_hashes'].items()
                    if name not in OWNED and digest(ROOT / name) != old]
    head = git('rev-parse', 'HEAD').decode().strip()
    staged = git('diff', '--cached', '--binary').decode('utf-8')
    status = git('status', '--porcelain=v1', '-z').decode('utf-8')
    check = subprocess.run(['git', 'diff', '--check', '--', *OWNED], cwd=ROOT,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    result = {
        'captured_at': datetime.datetime.now().astimezone().isoformat(),
        'head': head, 'head_unchanged': head == baseline['head'],
        'branch': git('branch', '--show-current').decode().strip(),
        'staged_diff_unchanged': staged == baseline['staged_diff'],
        'staged_diff_empty': not staged,
        'owned_files': changes,
        'store_changed_function_names': changed_functions,
        'store_unrelated_functions_preserved': set(changed_functions) == {'mark_ready', 'finish'},
        'preexisting_unowned_files_unchanged': unowned_unchanged,
        'preexisting_unowned_files_changed_during_review': unowned_changes,
        'other_tracked_review_area_files_changed': area_changes,
        'git_diff_check_exit': check.returncode,
        'status': [row for row in status.split('\0') if row],
        'note': 'No reset or restoration of concurrent work is performed. Changed unowned files are observations, not this review edits.',
    }
    (HERE / 'review-only.diff').write_text(''.join(diff), encoding='utf-8')
    (HERE / 'final-diff-check.log').write_bytes(check.stdout)
    (HERE / 'final-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key not in ('status',)},
                     ensure_ascii=False, indent=2))
    return 0 if (result['head_unchanged'] and result['staged_diff_unchanged']
                 and result['store_unrelated_functions_preserved'] and check.returncode == 0) else 1


if __name__ == '__main__':
    raise SystemExit(main())
