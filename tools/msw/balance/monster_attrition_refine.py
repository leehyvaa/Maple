"""Refine individual NORMAL species on published data without changing combat rules.

Mixed four-node chains can hide a weak species behind a strong one. Each species
is fitted on same-species chains with the real randomized 3/4-member encounter
size; the final check uses ordinary mixed chains and independent seeds.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from .monster_attrition_balance import AttritionHost, encounter
from .monster_calibration import battle, scale_monsters, FULL_HP_BP


def measure(host, squad, did, factors, seeds, forced=None):
    counts=[]
    for seed in seeds:
        hp={m['characterId']:FULL_HP_BP for m in squad}; wins=0
        for step in range(4):
            alive=[dict(m,currentHpBp=hp[m['characterId']]) for m in squad if hp[m['characterId']]>0]
            if not alive:break
            fight=encounter(host,did,'NORMAL',7919*seed+131*step+17,factors)
            if forced is not None:
                specimen=copy.deepcopy(forced)
                specimen=scale_monsters({'monsters':[specimen]},factors[specimen['monsterId']])['monsters'][0]
                fight['monsters']=[dict(copy.deepcopy(specimen),id=f'normal-{i}') for i in range(len(fight['monsters']))]
            result=battle(host,alive,fight,104729*seed+31*step+11)
            for cid,state in result['members'].items():hp[cid]=int(FULL_HP_BP*state['hp']/max(1,state['maxHp']))
            if result['winner']!='PARTY':break
            wins+=1
        counts.append(wins)
    return {'p3':sum(x>=3 for x in counts)/len(counts),'p4':sum(x>=4 for x in counts)/len(counts),
            'mean_cleared':sum(counts)/len(counts),'cleared':counts}


def score(row):
    return (max(0,.85-row['p3'])+max(0,row['p4']-.15),1-row['p3']+row['p4'],abs(row['mean_cleared']-3))


_WORKER={}
def initialize(root,reference):
    initial=json.loads(Path(reference).read_text(encoding='utf-8'))['initial_state']
    _WORKER['host']=AttritionHost(Path(root),initial)


def refine(did):
    host=_WORKER['host'];squad,reference=host.reference(host.dungeon_rows[did])
    training=list(range(101,125))+list(range(2001,2025));validation=list(range(3001,3049))
    pool=[r for r in host.rows('DungeonMonsterPoolData') if r['dungeonId']==did and r['monsterRole']=='NORMAL']
    factors={};species={}
    for row in pool:
        mid=row['monsterId'];specimen=None
        for seed in range(1,100):
            specimen=next((m for m in encounter(host,did,'NORMAL',seed,{})['monsters'] if m['monsterId']==mid),None)
            if specimen:break
        if specimen is None:raise ValueError(mid)
        lo,hi=.65,1.5;attempts=[]
        for _ in range(9):
            factor=math.sqrt(lo*hi)
            result=measure(host,squad,did,{mid:factor},training,forced=specimen)
            attempts.append((factor,result))
            if result['mean_cleared']<3:hi=factor
            else:lo=factor
        factor,result=min(attempts,key=lambda item:(score(item[1]),abs(math.log(item[0]))))
        factors[mid]=factor;species[mid]={'factor':factor,'training':result}
    result=measure(host,squad,did,factors,validation)
    host.verify()
    return {'dungeon_id':did,'reference':reference,'species':species,'validation':result,
            'training_seed_ranges':[[101,124],[2001,2024]],'validation_seed_range':[3001,3048]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0]);parser.add_argument('--root',default='.')
    parser.add_argument('--reference-account',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--dungeons',required=True);parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args(argv);results={};output=Path(args.output)
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,
            initargs=(str(Path(args.root).resolve()),args.reference_account)) as pool:
        futures=[pool.submit(refine,did) for did in args.dungeons.split(',')]
        for future in as_completed(futures):
            row=future.result();results[row['dungeon_id']]=row
            print(json.dumps({'dungeon_id':row['dungeon_id'],'factors':{k:v['factor'] for k,v in row['species'].items()},
                              'validation':row['validation']},ensure_ascii=False),flush=True)
            output.write_text(json.dumps({'dungeons':results},ensure_ascii=False,indent=2),encoding='utf-8')
    return 0


if __name__=='__main__':raise SystemExit(main())
