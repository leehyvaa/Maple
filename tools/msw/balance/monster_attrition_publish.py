"""Publish a complete attrition calibration once, then resync master data with existing builders.

Measured normal and boss corrections are applied to their shared species definitions.
Tier species keep a shared base and dungeon scales; large fitted scales are
normalized into that base so runtime bounds remain meaningful.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def csv_text(path,rows):
    raw=path.read_bytes();text=raw.decode('utf-8-sig');newline='\r\n' if '\r\n' in text else '\n'
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator=newline)
    writer.writeheader();writer.writerows(rows)
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+stream.getvalue().encode('utf-8')


def publish_species(root, work, result_path, publish):
    data=root/'RootDesk/MyDesk/Data/Catalogs';path=data/'MonsterFullData.csv'
    baseline=work/'species_publication_baseline.json';current=digest(path)
    if baseline.exists():
        if json.loads(baseline.read_text(encoding='utf-8'))['sha256']!=current:
            raise ValueError('Species inputs changed; refuse repeated or stale application')
    else:baseline.write_text(json.dumps({'sha256':current}),encoding='utf-8')
    results=json.loads(Path(result_path).read_text(encoding='utf-8'))['dungeons']
    rows=list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')));by_id={r['monsterId']:r for r in rows}
    pools=list(csv.DictReader((data/'DungeonMonsterPoolData.csv').open(encoding='utf-8-sig',newline='')))
    changes=[];seen=set()
    for did,result in results.items():
        allowed={r['monsterId'] for r in pools if r['dungeonId']==did and r['monsterRole']=='NORMAL'}
        if set(result['species'])!=allowed:raise ValueError('Refinement must cover the two NORMAL species: '+did)
        for mid,item in result['species'].items():
            factor=item['factor']
            if mid in seen or not math.isfinite(factor) or not .65<=factor<=1.5:raise ValueError('Invalid or duplicate species scale: '+mid)
            seen.add(mid)
            for field in ['hp','attack']:
                before=int(by_id[mid][field]);after=max(1,round(before*factor));by_id[mid][field]=str(after)
                changes.append({'monster_id':mid,'field':field,'before':before,'after':after})
    candidate=csv_text(path,rows)
    (work/'species_publication_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
    if publish:
        (work/'before_species_MonsterFullData.csv').write_bytes(path.read_bytes())
        path.write_bytes(candidate)
    print(json.dumps({'published':publish,'species_updated':len(seen),'stat_cells':len(changes)}));return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.splitlines()[0]);p.add_argument('--root',default='.')
    p.add_argument('--work',required=True);p.add_argument('--publish',action='store_true')
    p.add_argument('--species-refinement');a=p.parse_args(argv)
    root=Path(a.root).resolve();work=Path(a.work);data=root/'RootDesk/MyDesk/Data/Catalogs'
    if a.species_refinement:return publish_species(root,work,a.species_refinement,a.publish)
    source=[data/'MonsterFullData.csv',data/'CombatRuntimeRuleData.csv']
    baseline_path=work/'publication_baseline.json'
    baseline={str(path.relative_to(root)):digest(path) for path in source}
    if baseline_path.exists():
        if json.loads(baseline_path.read_text(encoding='utf-8'))!=baseline:raise ValueError('Publication inputs changed; refuse a repeated or stale application')
    else:baseline_path.write_text(json.dumps(baseline,indent=2),encoding='utf-8')
    stages={name:json.loads((work/(name+'.json')).read_text(encoding='utf-8'))['dungeons']
            for name in ['normal','boss','hidden','dimensional']}
    if any(len(rows)!=20 for rows in stages.values()):raise ValueError('All four calibration stages must cover 20 dungeons')
    read=lambda name:list(csv.DictReader((data/(name+'.csv')).open(encoding='utf-8-sig',newline='')))
    monsters=read('MonsterFullData');by_monster={r['monsterId']:r for r in monsters}
    rules=read('CombatRuntimeRuleData');by_rule={r['ruleId']:r for r in rules}
    pools=read('DungeonMonsterPoolData');assignments={}
    for row in pools:
        if row['monsterRole'] in ('NORMAL','BOSS'):
            did,role=row['dungeonId'],row['monsterRole'];stage='normal' if role=='NORMAL' else 'boss'
            result=stages[stage][did]
            assignments[row['monsterId']]={'hp':result['factor'],
                                           'attack':result.get('attack_factor',result['factor'])}
    for row in pools:
        if row['monsterRole']=='ELITE' and row['monsterId'] not in assignments:
            did=row['dungeonId']
            assignments[row['monsterId']]={'hp':stages['normal'][did]['factor'],
                                           'attack':stages['normal'][did]['factor']}
    changes=[]
    for mid,scales in sorted(assignments.items()):
        row=by_monster[mid]
        for key,scale in scales.items():
            before=int(row[key]);after=max(1,round(before*scale));row[key]=str(after)
            changes.append({'monster_id':mid,'field':key,'before':before,'after':after})
    # Existing entry factors remain exactly once, as measured. Shared elites select the next
    # grade NORMAL profile; preserving the map also avoids changing invasion-only base stats.
    by_rule['DUNGEON_ELITE_DEBUFF_BP_JSON']['stringValue']='{}'
    by_rule['DUNGEON_ELITE_DEBUFF_BP_JSON']['description']='Retired elite stat scaling; elites use next-grade NORMAL stats and permanent damage modifiers'
    for stage,key,pool_name in [('hidden','HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON','DungeonHiddenBossPoolData'),
                                ('dimensional','DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON','DungeonDimensionalBossPoolData')]:
        old=json.loads(by_rule[key]['stringValue']);desired={did:old.get(did,10000)*r['factor'] for did,r in stages[stage].items()}
        identities={r['dungeonId']:r['monsterId'] for r in read(pool_name)}
        for mid in sorted(set(identities.values())):
            ids=[did for did,m in identities.items() if m==mid]
            base_scale=max(1.,max(desired[did] for did in ids)/45000.)
            if base_scale!=1.:
                for field in ['hp','attack']:
                    row=by_monster[mid];before=int(row[field]);after=max(1,round(before*base_scale));row[field]=str(after)
                    changes.append({'monster_id':mid,'field':field,'before':before,'after':after})
            for did in ids:desired[did]=max(1,min(50000,round(desired[did]/base_scale)))
        by_rule[key]['stringValue']=json.dumps(dict(sorted(desired.items())),separators=(',',':'))
    candidates={'MonsterFullData.csv':csv_text(source[0],monsters),'CombatRuntimeRuleData.csv':csv_text(source[1],rules)}
    (work/'publication_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
    if a.publish:
        for path in source:
            # Restore inputs automatically if the paired CSV publication fails before completion.
            (work/('before_'+path.name)).write_bytes(path.read_bytes())
        try:
            for name,content in candidates.items():(data/name).write_bytes(content)
        except Exception:
            for path in source:path.write_bytes((work/('before_'+path.name)).read_bytes())
            raise
    print(json.dumps({'published':a.publish,'species_updated':len(assignments),'stat_cells':len(changes),
                     'ordinary_elite_damage_done_by_dungeon':json.loads(by_rule['DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON']['stringValue']),
                     'ordinary_elite_damage_taken_bp':10000,
                     'invasion_elite_damage_done_bp':int(by_rule['DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP']['integerValue']),
                     'invasion_elite_damage_taken_bp':int(by_rule['DUNGEON_ELITE_ENTRY_DAMAGE_TAKEN_BP']['integerValue'])},ensure_ascii=False))
    return 0

if __name__=='__main__':raise SystemExit(main())
