"""Controlled strengths for existing mechanic tests; keep live mechanics intact."""
import copy
import json
from pathlib import Path

CASES = json.loads((Path(__file__).resolve().parents[2] / 'fixtures/skill_mechanics_scalar_cases.json').read_text(encoding='utf-8'))['cases']


def controlled_strengths(rows):
    result = copy.deepcopy(rows)
    for row in result:
        case = CASES.get(row.get('skillId', row.get('stageSkillId')))
        if case is None:
            continue
        parameters = row.get('parameters')
        serialized = parameters is None
        if serialized:
            parameters = json.loads(row['parametersJson'])
        for path, value in case['parameters']:
            target = parameters
            for key in path[:-1]:
                target = target[key]
            # A changed live operation graph must fail, not be restored by a fixture.
            if path[-1] not in target:
                raise AssertionError('Numeric fixture path missing: ' + str(path))
            target[path[-1]] = value
        if serialized:
            row['parametersJson'] = json.dumps(parameters, ensure_ascii=False)
        if 'cooldownSec' in case:
            row['cooldownSec'] = case['cooldownSec']
    return result
