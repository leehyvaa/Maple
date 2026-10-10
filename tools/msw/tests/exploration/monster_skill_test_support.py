"""Legacy monster effect inputs with current catalog identity and visual ownership."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


def legacy_effect_rows(rows):
    """Detach rows and freeze effects without restoring retired grade classifications."""
    frozen = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
    result = []
    for current in rows:
        row = {**current, **frozen.get(current['skillId'], {}), 'grade': current['grade']}
        owner = json.loads(current['parametersJson']).get('compatibilityVisualOf')
        if owner:
            parameters = json.loads(row['parametersJson'])
            parameters['compatibilityVisualOf'] = owner
            row['parametersJson'] = json.dumps(parameters)
        result.append(row)
    return result
