"""Freeze owned-definition compatibility from the shipped a23 code, not a current candidate.

The extractor runs the original catalog parsers against an isolated git archive.
--write updates local authoring assets only. No Maker, network or DataStorage calls.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[3]
RELEASE = 'a23a64a6a1805e506e95f4705924e4008c46e1fd'
NAME = 'ReleasedOwnedDefinitionData'
HEADERS = ['entryKey', 'kind', 'id', 'aliasesJson', 'definitionJson', 'sourceRevision']
sys.path.insert(0, str(ROOT / 'tools/msw'))
import mlua_test_harness as harness


def mix(value, raw):
    data = str(raw).replace('\r\n', '\n').replace('\r', '\n').encode('utf-8')
    for byte in str(len(data)).encode() + b':' + data:
        value = (value * 131 + byte) % 2147483647
    return value


def fingerprint(rows):
    value = mix(mix(17, len(HEADERS)), len(rows))
    for column in HEADERS:
        value = mix(value, column)
    for row in rows:
        for column in HEADERS:
            value = mix(value, row[column])
    return value


def extract():
    rows = []
    with tempfile.TemporaryDirectory(prefix='de-owned-release-') as temporary:
        source = Path(temporary)
        archive = subprocess.check_output(['git', 'archive', RELEASE, 'RootDesk/MyDesk'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
            for member in bundle.getmembers():
                assert (source / member.name).resolve().is_relative_to(source.resolve())
            bundle.extractall(source, filter='data')
        original_root = harness.ROOT
        try:
            harness.ROOT = source
            host = harness.create_harness()
        finally:
            harness.ROOT = original_root
        lua, tables = host.lua, {}
        for path in (source / 'RootDesk/MyDesk/Data').rglob('*.csv'):
            with path.open(encoding='utf-8-sig', newline='') as stream:
                records = list(csv.DictReader(stream))

            def find_row(_, column, value, records=records):
                found = next((row for row in records if row.get(column) == value), None)
                return None if found is None else lua.table_from({
                    'GetItem': lambda _, key, row=found: row.get(key, '')})

            tables[path.stem] = lua.table_from({
                'GetRowCount': lambda _, records=records: len(records),
                'GetCell': lambda _, index, column, records=records: records[int(index)-1].get(column, ''),
                'FindRow': find_row})
        lua.globals()._DataService = lua.table_from({'GetTable': lambda _, name: tables.get(name)})
        inventory = {path.stem: path for path in (source / 'RootDesk/MyDesk').rglob('*.mlua')}
        visited = set()

        def load(name):
            if name in visited or name not in inventory:
                return
            visited.add(name)
            text = inventory[name].read_text(encoding='utf-8-sig')
            for child in re.findall(r'\b_([A-Z]\w*)\s*[:.]', text):
                load(child)
            host.load_class(name)

        for name in ['SkillDefinitionCatalogLogic', 'MonsterSkillCatalogLogic',
                     'UniqueSkillEvolutionCatalogLogic', 'EquipmentCatalogLogic',
                     'CharacterLifecycleCatalogLogic', 'SquadRuleCatalogLogic']:
            load(name)
            target = lua.globals()['_' + name]
            assert target.EnsureLoaded(target), name
        source_skills = lua.globals()._SkillSourceCatalogLogic
        assert source_skills.EnsureFirstJobUniqueSkills(source_skills)

        def detached(value):
            return json.loads(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, value))

        def add(kind, key, definition, aliases=()):
            rows.append({'entryKey': kind + ':' + key, 'kind': kind, 'id': key,
                         'aliasesJson': json.dumps(sorted(set(aliases)), ensure_ascii=False, separators=(',', ':')),
                         'definitionJson': json.dumps(detached(definition), ensure_ascii=False,
                                                      sort_keys=True, separators=(',', ':')),
                         'sourceRevision': RELEASE})

        skill = lua.globals()._SkillDefinitionCatalogLogic
        for key, entry in skill.Skills.items():
            add('SLOT', key, entry, [alias for alias, target in skill.SlotAliasToSkillId.items() if target == key])
        for key, entry in skill.UniqueSkills.items():
            add('UNIQUE', key, entry, [alias for alias, target in skill.UniqueAliasToSkillId.items() if target == key])
        for key, entry in source_skills.FirstJobUniqueSkills.items():
            add('UNIQUE', key, entry)
        evolution = lua.globals()._UniqueSkillEvolutionCatalogLogic
        for key, entry in evolution.Stages.items():
            add('EVOLUTION', key, entry, [entry.id + '@' + str(int(entry.stage))])
        equipment = lua.globals()._EquipmentCatalogLogic
        for key in equipment.TemplateOrder.values():
            add('EQUIPMENT', key, equipment.Templates[key],
                [alias for alias, entry in equipment.Templates.items() if alias != key and entry.id == key])
        growth, lifecycle, squad = (lua.globals()['_' + name] for name in
                                   ['SkillGrowthRuleCatalogLogic', 'CharacterLifecycleCatalogLogic', 'SquadRuleCatalogLogic'])
        limits = {'uniqueStages': evolution.GetMaximumStage(evolution),
                  'uniqueLevels': growth.GetMaximumPowerScoreLevel(growth, 'UNIQUE_LEVEL'),
                  'inheritedLevels': growth.GetMaximumPowerScoreLevel(growth, 'INHERITED_LEVEL'),
                  'masteryLevels': growth.GetMasteryMaxLevel(growth),
                  'skillSlots': growth.GetMaximumSlotCount(growth),
                  'promotionPotentialCap': lifecycle.GetLifecycleRule(lifecycle).promotionPotentialCap}
        for key in ['REGULAR_SQUAD_COUNT', 'REGULAR_MEMBER_MAX', 'REGULAR_MEMBER_REQUIRED',
                    'CHAMPIONS_SOURCE_MEMBER_REQUIRED', 'SPECIAL_MEMBER_REQUIRED', 'LEAGUE_MEMBER_REQUIRED']:
            limits[key] = squad.GetInteger(squad, key)
        add('LIMITS', 'a23', lua.table_from(limits))
        for kind, entries in growth.PowerScores.items():
            add('POWER_SCORE', kind, entries)
        for level, entry in growth.MasteryLevels.items():
            add('MASTERY_LEVEL', str(int(level)), entry)
        assert not list(lua.globals().security_error_logs.values()), 'released catalog validation logged errors'
    rows.sort(key=lambda row: row['entryKey'])
    assert len({row['entryKey'] for row in rows}) == len(rows)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    rows = extract()
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=HEADERS, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    raw = out.getvalue()
    checksum = fingerprint(rows)
    base = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
    summary = {'schemaVersion': 1, 'sourceRevision': RELEASE, 'rowCount': len(rows),
               'fingerprint': checksum, 'utf8Bytes': len(raw.encode('utf-8')),
               'sha256': hashlib.sha256(raw.encode('utf-8')).hexdigest(),
               'counts': {kind: sum(row['kind'] == kind for row in rows) for kind in sorted({row['kind'] for row in rows})}}
    if args.write:
        (base / (NAME + '.csv')).write_text(raw, encoding='utf-8', newline='')
        metadata = json.loads((base / 'EquipmentData.userdataset').read_text(encoding='utf-8-sig'))
        identity = str(uuid.uuid5(uuid.NAMESPACE_URL, 'DungeonExplorers/' + RELEASE + '/' + NAME))
        metadata['EntryKey'] = 'userdataset://' + identity
        metadata['CoreVersion'] = json.loads((ROOT / 'Environment/config').read_text(encoding='utf-8'))['CoreVersion']
        metadata['UsePublish'], metadata['UseService'] = 1, 0
        metadata['ContentProto']['Json'].update(name=NAME, id=identity, serveronly=False, syncDataSetWebUrl='')
        (base / (NAME + '.userdataset')).write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        manifest_path = base / 'DataSetManifestData.csv'
        with manifest_path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream); fields = reader.fieldnames; manifest = list(reader)
        manifest = [row for row in manifest if row['dataSetName'] != NAME]
        manifest.append({'dataSetName': NAME, 'category': 'COMPATIBILITY', 'primaryKey': 'entryKey',
                         'minRows': str(len(rows)), 'cardinalityMode': 'EXACT',
                         'maintainerNote': 'Frozen a23 owned definitions; regenerate only from approved released source'})
        with manifest_path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader(); writer.writerows(manifest)
        manifest_output = ROOT / 'tools/msw/fixtures/resilience/released_owned_catalog_manifest.json'
        manifest_output.write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    else:
        assert (base / (NAME + '.csv')).read_text(encoding='utf-8') == raw, 'released owned snapshot drift'
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
