"""Run the review's host regressions and retain their exact output.

No Maker/live account calls, generated game data, index changes, or commits.
An existing evidence file is never overwritten.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = next(p for p in Path(__file__).resolve().parents if (p / '.git').exists())
EVIDENCE = Path(__file__).resolve().parent
PYTHON_TESTS = [
    'ui/operator_workspace_regression.py',
    'storage/operator_player_read_contract_regression.py',
    'storage/operator_player_management_regression.py',
    'storage/operator_compensation_contract_regression.py',
    'storage/operator_operation_inbox_regression.py',
    'exploration/combat_death_presentation_regression.py',
    'economy/first_escape_objective_regression.py',
    'lifecycle/level_up_monster_skill_regression.py',
    'lifecycle/unique_selection_inheritance_regression.py',
    'exploration/monster_skill_regression.py',
    'exploration/inherited_unique_combat_regression.py',
    'storage/run_history_size_regression.py',
    'ui/combat_effect_lifetime_regression.py',
    'ui/passive_presentation_regression.py',
    'ui/skill_presentation_coverage_regression.py',
    'ui/skill_retirement_regression.py',
    'ui/unique_skill_edit_parent_regression.py',
]


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'validation_final.json'
    if Path(name).name != name or not name.endswith('.json'):
        raise SystemExit('Use a new JSON filename inside this evidence directory')
    destination = EVIDENCE / name
    if destination.exists():
        raise SystemExit('Evidence exists; choose a new filename')
    commands = [[sys.executable, '-B', 'tools/msw/tests/' + p] for p in PYTHON_TESTS]
    commands += [
        ['node', 'tools/msw/tests/tooling/monster_animation_regression.cjs'],
        ['node', '--test', 'tools/msw/tests/tooling/operations_admin_builder.test.cjs'],
        ['node', 'tools/msw/tests/run_architecture_review.cjs', '--list'],
        ['git', 'diff', '--check'],
    ]
    results = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
    sources = ['RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua',
               'RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua',
               'tools/msw/tests/test_catalog.json']

    def hashes():
        return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources}

    before = hashes()
    for command in commands:
        started = time.monotonic()
        try:
            run = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', timeout=180)
            output, exit_code = run.stdout, run.returncode
        except subprocess.TimeoutExpired as exc:
            output, exit_code = str(exc), 124
        count = re.search(r'Ran (\d+) tests?', output) or re.search(r'(?:#|ℹ) tests (\d+)', output)
        record = {'command': command, 'exitCode': exit_code,
                  'tests': int(count.group(1)) if count else None,
                  'seconds': round(time.monotonic() - started, 3), 'output': output}
        results.append(record)
        print(json.dumps({k: v for k, v in record.items() if k != 'output'}, ensure_ascii=False), flush=True)
        if exit_code:
            print(output[-12000:], flush=True)
        # Preserve results as they become available, even if this session is interrupted.
        data = {'scope': 'Lua/Node host only; no Maker runtime or live account mutation',
                'sourceBefore': before, 'sourceAfter': hashes(), 'results': results,
                'complete': len(results) == len(commands)}
        destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    unchanged = before == hashes()
    print(json.dumps({'allExitZero': all(r['exitCode'] == 0 for r in results),
                      'sourceUnchanged': unchanged, 'commands': len(results),
                      'countedTests': sum(r['tests'] or 0 for r in results)}, ensure_ascii=False))
    return 0 if unchanged and all(r['exitCode'] == 0 for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
