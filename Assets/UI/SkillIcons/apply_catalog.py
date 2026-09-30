"""Apply reviewed D3vBO static skill icons; never change casting/hit effects."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSETS = Path(__file__).parent

def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def write(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

manifest = read('Assets/UI/SkillIcons/manifest.json')
assert manifest['groupCode'] == 'D3vBO'
items = manifest['items']
assert len({item['id'] for item in items}) == len(items)
skills = read('master/monster_skills.json')
by_id = {row['skillId']: row for row in skills}
sources = read('master/skill_icons.json')
source_by_id = {row['skillId']: row for row in sources['rows']}
animations = read('master/monster_skill_animations.json')
animation_by_id = {row['skillId']: row for row in animations['rows']}
for item in items:
    assert item['status'] == 'uploaded' and item['metadataReady']
    assert item['width'] == item['height'] == 32 and item['alphaZero'] > 0
    row = by_id[item['id']]
    assert row['displayName'] == item['name']
    assert row['iconRuid'] in (item['previousRuid'], item['ruid'])
    row['iconRuid'] = item['ruid']
    animation_by_id[item['id']]['iconRuid'] = item['ruid']
    source_by_id[item['id']] = {
        'skillId': item['id'], 'displayName': item['name'], 'kind': 'MONSTER',
        'referenceName': '고유스킬 50종의 공식 32px 아이콘',
        'packId': 'group/D3vBO', 'iconRuid': item['ruid'],
        'sourceName': item['name'] + ' · 전용 생성 아이콘',
        'origin': 'GENERATED_GROUP', 'groupCode': 'D3vBO', 'type': 'sprite',
        'width': 32, 'height': 32, 'relPath': 'icon', 'path': item['path'],
        'thumbnail': '../../' + item['path'], 'sha256': item['sha256'],
    }
sources['rows'] = list(source_by_id.values())
sources['schemaVersion'] = 2
sources['source'] = 'MSW official static icons and reviewed D3vBO imagegen icons'
sources['policy'] = 'One distinct 32px static sprite per live skill/stage; animation thumbnails are forbidden. Casting/hit animation RUIDs are separate.'
write('master/monster_skills.json', skills)
write('master/monster_skill_animations.json', animations)
write('master/skill_icons.json', sources)
print('Applied', len(items), 'static skill icons; publish with generate_monster_skills.cjs --publish')
