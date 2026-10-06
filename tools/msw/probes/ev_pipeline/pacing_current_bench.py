import sys,json,statistics,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.msw.balance import monster_calibration as mc
from tools.msw.balance.catalog_snapshot import CatalogSnapshot

def measure(args):
    root,initial_path,dungeon,seeds,factor,start_seed,ratios,boss_start_bp=args
    initial=json.loads(Path(initial_path).read_text(encoding='utf-8'))['initial_state']
    h=mc.CalibrationHost(Path(root),initial)
    grade=next(g for g,p in mc.GRADE_PREFIX.items() if dungeon.startswith(p))
    path=[s for g in mc.GRADES for s in mc.upgrade_path(h,g)]
    powers=[(h.power(s),s) for s in path]
    rec=h.dungeon_rows[dungeon]['recommended_power']
    selected=[]
    for pct in ratios:
        power,state=min(powers,key=lambda p:abs(p[0]-rec*pct))
        if not selected or power!=selected[-1][0]: selected.append((power,state))
    results=[]
    def role_factor(role):
        if isinstance(factor,dict):
            value=factor.get(dungeon,factor.get(grade,factor.get('default',1.)))
            return value.get(role,value.get('default',1.)) if isinstance(value,dict) else value
        return factor
    for power,state in selected:
        counters={'NORMAL':0,'ELITE':0,'BOSS':0};ticks={k:[] for k in counters};boss_totals=[]
        for seed in range(start_seed,start_seed+seeds):
            squad=h.squad(state,seed=seed)
            for role in ('NORMAL','ELITE'):
                enc=mc.cached_encounter(h,dungeon,role,7919*seed+13)
                scale=role_factor(role)
                mc.scale_monsters(enc,scale,scale)
                r=mc.battle(h,squad,enc,104729*seed+7)
                counters[role]+=r['winner']=='PARTY';ticks[role].append(r['endTick'])
            enc=mc.cached_encounter(h,dungeon,'BOSS',7919*seed+13)
            scale=role_factor('BOSS')
            mc.scale_monsters(enc,scale,scale)
            boss_hp=None;boss_total=0
            if boss_start_bp<10000:
                # Shared boss: another party's damage already landed before this squad's first attempt.
                boss_max=next(m for m in enc['monsters'] if m.get('boss'))['maxHp']
                boss_hp=max(1,boss_max*boss_start_bp//10000)
            for attempt,injury in enumerate(mc.INJURY_SEQUENCE):
                squad=h.squad(state,seed=seed,injury=injury)
                r=mc.battle(h,squad,json.loads(json.dumps(enc)),104729*seed+7+977*attempt,boss_hp)
                ticks['BOSS'].append(r['endTick'])
                boss_total+=r['endTick']
                boss=next(m for m in r['monsters'] if m['boss'])
                if r['winner']=='PARTY' or boss['hp']==0:
                    counters['BOSS']+=1;break
                boss_hp=boss['hp']
            boss_totals.append(boss_total)
        results.append({'ratio':power/rec,'power':power,'state':state,
                        'win':{k:v/seeds for k,v in counters.items()},
                        'ticks':{k:statistics.mean(v) for k,v in ticks.items()},
                        'boss_total_ticks':statistics.mean(boss_totals)})
    h.verify()
    return {'dungeon':dungeon,'recommended':rec,'seeds':seeds,'factor':factor,'points':results,
            'input_hashes':h.inputs,'start_seed':start_seed,'boss_start_hp_bp':boss_start_bp}

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Current continuous-level monster pacing bench; actual authored battles, not a 90-day account run.')
    parser.add_argument('--snapshot', required=True)
    parser.add_argument('--initial-state', required=True, help='Committed account.json or a document containing its actual initial_state')
    parser.add_argument('--out', required=True)
    parser.add_argument('--seeds', type=int, default=16)
    parser.add_argument('--start-seed', type=int, default=1)
    parser.add_argument('--dungeons', help='Comma-separated dungeon ids; default is all 20 regular dungeons')
    parser.add_argument('--ratios', default='0.3,0.6,0.9,1.2,1.5', help='Comma-separated party/recommended power ratios to sample')
    parser.add_argument('--boss-start-hp-bp', type=int, default=10000, help='Boss HP (basis points) before the first attempt; <10000 models shared-boss damage by other parties')
    parser.add_argument('--factor', default='1', help='Analysis-only HP/offense multiplier or JSON file; use 1 for a stat-patched snapshot')
    args = parser.parse_args()
    if args.seeds < 1 or args.start_seed < 1:
        parser.error('Seeds and start seed must be positive')
    source = CatalogSnapshot(args.snapshot)
    source.verify()
    root = str(source.root)
    out = Path(args.out)
    if out.exists():
        parser.error('Use a new output path; completed evidence is never overwritten')
    out.parent.mkdir(parents=True, exist_ok=True)
    factor_file = Path(args.factor)
    factor = json.loads(factor_file.read_text(encoding='utf-8')) if factor_file.is_file() else float(args.factor)
    dungeons = args.dungeons.split(',') if args.dungeons else ['DUN_'+g+'_'+t for g in mc.GRADES for t in mc.THEMES]
    rows = []
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(measure, (root, args.initial_state, dungeon, args.seeds, factor, args.start_seed, tuple(float(x) for x in args.ratios.split(',')), args.boss_start_hp_bp)): dungeon for dungeon in dungeons}
        for future in as_completed(futures):
            row = future.result()
            rows.append(row)
            out.write_text(json.dumps({'status':'RUNNING','snapshot_id':source.snapshot_id,'rows':rows,'seconds':time.monotonic()-start}, ensure_ascii=False, indent=1), encoding='utf-8')
            print(row['dungeon'], flush=True)
    source.verify()
    out.write_text(json.dumps({'status':'COMPLETED','snapshot_id':source.snapshot_id,'rows':rows,'seconds':time.monotonic()-start}, ensure_ascii=False, indent=1), encoding='utf-8')
