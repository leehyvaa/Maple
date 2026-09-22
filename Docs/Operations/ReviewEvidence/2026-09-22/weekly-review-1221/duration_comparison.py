"""Compare HEAD's original Ticks with current Ticks in isolated Lua fixtures.

No working-tree product file is replaced. Both sides use the final regression
fixture's real EnsureLoaded and CSV tables; only the old method is rebound in
the reference harness after setup.
"""
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
scheduler_mode = '--scheduler' in sys.argv
test_name = 'monster_skill_scheduler_regression.py' if scheduler_mode else 'monster_skill_duration_regression.py'
TEST = ROOT / 'tools/msw/tests/exploration' / test_name
sys.path.insert(0, str(TEST.parent))
SOURCE = 'RootDesk/MyDesk/Combat/Domain/MonsterSkillCombatLogic.mlua'
spec = importlib.util.spec_from_file_location('duration_regression', TEST)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
case = module.MonsterSkillSchedulerRegression if scheduler_mode else module.MonsterSkillDurationRegression
original_setup = case.setUp
source = subprocess.check_output(['git', 'show', 'HEAD:' + SOURCE], cwd=ROOT).decode('utf-8-sig')
body = re.search(r'^\tmethod integer Ticks\(number seconds\)\s*\n(.*?)^\tend\s*$', source, re.M | re.S).group(1)
assert 'DEFAULT_HEADLESS_TICK_MS' in body


def reference_setup(self):
    original_setup(self)
    self.lua.globals()._MonsterSkillCombatLogic.Ticks = self.lua.eval(
        'function(self, seconds)\n' + body + '\nend')


results = []
for label, setup in [('HEAD_Ticks_in_memory', reference_setup), ('current_source', original_setup)]:
    case.setUp = setup
    output = io.StringIO()
    suite = (unittest.TestSuite(case(name) for name in [
        'test_dot_deadline_is_not_skipped_and_matches_integer_ticks',
        'test_catalog_cast_registers_the_authored_dot_deadline']) if scheduler_mode
        else unittest.defaultTestLoader.loadTestsFromTestCase(case))
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    row = {'variant': label, 'tests': result.testsRun, 'failures': len(result.failures),
           'errors': len(result.errors), 'ok': result.wasSuccessful(), 'output': output.getvalue()}
    results.append(row)
    print(label, 'tests=', row['tests'], 'failures=', row['failures'], 'errors=', row['errors'])
    print(output.getvalue())
case.setUp = original_setup
report = {'command': 'python -B ' + Path(__file__).relative_to(ROOT).as_posix() + (' --scheduler' if scheduler_mode else ''),
          'referenceSource': SOURCE, 'referenceSourceSha256': hashlib.sha256(source.encode()).hexdigest(),
          'mode': 'In-memory HEAD method comparison; no product rollback', 'results': results}
output_path = (Path(__file__).with_name('scheduler_timing_comparison.json') if scheduler_mode
               else Path(__file__).with_suffix('.json'))
output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
raise SystemExit(0 if results[0]['tests'] == 2 and results[0]['failures'] == 2
                 and results[0]['errors'] == 0 and results[1]['tests'] == 2 and results[1]['ok'] else 1)
