"""Large, resumable combat-power studies. All engine mutations are host-local."""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import copy
import csv
import gzip
import hashlib
import json
import os
import tempfile
import time
import zipfile
from collections import Counter
from pathlib import Path

from .catalog_snapshot import CatalogSnapshot, canonical
from .power_host import PowerHost
from .power_sampling import Designer, default_config, fingerprint, seeded, set_skills
from .power_statistics import arm_estimates, effect_rows, summarize, outliers

ROOT=Path(__file__).resolve().parents[3]


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
    os.replace(temporary,path)


def tool_hashes():
    names=['power_host.py','power_sampling.py','power_statistics.py','power_study.py','power_study_report.py','power_simulator.py']
    return {name:sha(Path(__file__).with_name(name)) for name in names}|{'mlua_test_harness.py':sha(ROOT/'tools/msw/mlua_test_harness.py')}


def validate_config(c):
    if set(c)!=set(default_config()):raise ValueError('Unknown/missing study configuration key')
    for key,lo,hi in [('replicas',1,12),('item_contexts',2,120),('chains',2,20),('synergy_pairs',1,30)]:
        if type(c[key]) is not int or not lo<=c[key]<=hi:raise ValueError(f'{key} must be {lo}..{hi}')
    for key,allowed in [('promotions',set(range(5))),('modes',{1,3}),('stat_steps',{1,2,3,5,10})]:
        if not c[key] or any(type(v)is not int for v in c[key]) or len(set(c[key]))!=len(c[key]) or not set(c[key])<=allowed:raise ValueError(key)
    if type(c['design_seed']) is not int or c['design_seed']<1:raise ValueError('design_seed')
    if not 2<=len(c['seeds'])<=100 or len(set(c['seeds']))!=len(c['seeds']) or any(type(s)is not int or not 1<=s<2**30 for s in c['seeds']):raise ValueError('seeds')
    if not 3<=len(c['scales'])<=15 or any(type(v) not in (int,float) or not .1<=v<=8 for v in c['scales']) or c['scales']!=sorted(set(c['scales'])):raise ValueError('scales')


def make_references(host,ctx,config):
    designer=Designer(host,config)
    references=[];powers=[]
    for scale in config['scales']:
        row=[]
        for index,style in enumerate(('physical','magic')):
            b=copy.deepcopy(ctx['empty'])
            b['character']['stats']={k:max(1,round(v*scale)) for k,v in b['character']['stats'].items()}
            b['equipment']['weapon']=designer.weapon_map[(style,ctx['weapon_level'])]
            family=designer.families[(ctx['promotion']+ctx['replica']+index+4)%len(designer.families)]
            b['character']['uniqueSkillId']=f'unique_v2_{family}_s{ctx["promotion"]+1}'
            b=designer.fill(b,min(ctx['promotion']+1,ctx['background_count']+1),ctx['id']+f':opponent{index}')
            row.append(host.snapshot(b))
        references.append(row);powers.append(sum(s['power'] for s in row)/len(row))
    if powers!=sorted(set(powers)):raise ValueError('Reference ladder has duplicate/nonincreasing powers')
    return {'anchors':references,'powers':powers,'companions':[host.snapshot(b) for b in ctx['companions']]}


def checked_snapshot(host,build):
    result=host.snapshot(build)
    c=build['character']
    if any(result['skillSlots'][k]!=v for k,v in c['skillSlots'].items()):raise ValueError('Skill normalized during study')
    context={'stats':result['stats'],'weaponDamageType':str(result['equipmentBonuses'].get('attackType','')).lower(),
             'weaponRange':result['equipmentBonuses'].get('rangeMilli',0)/1000}
    valid=host.call('SkillLoadoutPolicyLogic','ValidateLoadout',c,context)
    if not valid['ok']:raise ValueError('Illegal loadout: '+str(valid['code']))
    expected=c.get('equippedUniqueSkillId',c['uniqueSkillId'])
    if result['uniqueSkillId']!=expected:raise ValueError(f'Unique selection normalized: {expected}/{result["uniqueSkillId"]}')
    return result


def task_worker(args):
    source,ctx,config,folder,run_id,frozen_references=args
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    host=PowerHost(Path(source),verify_each_snapshot=False)
    refs=frozen_references or make_references(host,ctx,config)
    snapshots={key:checked_snapshot(host,b) for key,b in ctx['builds'].items()}
    results={};battles=0
    raw=folder/'matches.jsonl.gz'
    with gzip.open(raw,'wt',encoding='utf-8',newline='\n') as stream:
        for mode in config['modes']:
            arms={}
            for key,snapshot in snapshots.items():
                curves=[];draws=0
                for seed in config['seeds']:
                    curve=[]
                    # Independent context streams, common random numbers within
                    # each paired experiment and side-swap.
                    actual_seed=int(fingerprint([ctx['id'],seed])[:8],16)%2147483646+1
                    for level,opponents in enumerate(refs['anchors']):
                        scores=[]
                        for opponent_index,opponent in enumerate(opponents):
                            for side in (0,1):
                                left,right=(snapshot,opponent) if side==0 else (opponent,snapshot)
                                result=host.duel(left,right,actual_seed,mode,refs['companions'])
                                score=result['score'] if side==0 else 1-result['score']
                                unit=next(u for u in result['units'] if u['id']==('C01' if side==0 else 'R01'))
                                row={'context':ctx['id'],'build':key,'mode':mode,'seed':seed,'actual_seed':actual_seed,
                                    'level':level,'opponent':opponent_index,'side':side,'score':score,'draw':result['draw'],
                                    'ticks':result['endTick'],'source_winner':result['winner'],'rng_draws':result['rngDraws'],
                                    'damage':unit['damage'],'healing':unit['healing'],'hp':unit['hp'],'casts':unit['casts']}
                                stream.write(canonical(row)+'\n');scores.append(score);draws+=int(result['draw']);battles+=1
                        curve.append(sum(scores)/len(scores))
                    curves.append(curve)
                arms[key]={'curves':curves,'current_power':snapshot['power'],'draws':draws}
                host.lua.gccollect()
            arm_estimates(arms,refs['powers'],ctx['id'],mode)
            results[str(mode)]={'effects':effect_rows(ctx,arms,mode),'arms':arms}
    host.verify()
    payload={'run_id':run_id,'context_id':ctx['id'],'references':refs,'results':results,
             'battles':battles,'inputs':host.inputs,'adaptations':host.adaptations}
    payload_path=folder/'result.json.gz'
    with gzip.open(payload_path,'wt',encoding='utf-8') as stream:json.dump(payload,stream,ensure_ascii=False,allow_nan=False)
    write(folder/'COMMITTED.json',{'run_id':run_id,'files':{p.name:sha(p) for p in (raw,payload_path)},'battles':battles})
    return {'context':ctx['id'],'battles':battles}


def load_task(folder,run_id):
    folder=Path(folder);commit_path=folder/'COMMITTED.json'
    if not commit_path.exists():return None
    commit=read(commit_path)
    if commit.get('run_id')!=run_id or set(commit.get('files',{}))!={'matches.jsonl.gz','result.json.gz'}:raise ValueError('Task commit identity mismatch')
    for name,value in commit['files'].items():
        if sha(folder/name)!=value:raise ValueError('Committed study task changed: '+str(folder/name))
    with gzip.open(folder/'result.json.gz','rt',encoding='utf-8') as stream:payload=json.load(stream)
    if payload.get('run_id')!=run_id:raise ValueError('Task payload identity mismatch')
    return payload


def csv_write(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r if k!='bootstrap'))
    with Path(path).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader()
        for r in rows:writer.writerow({k:json.dumps(r.get(k),ensure_ascii=False) if isinstance(r.get(k),(dict,list)) else r.get(k) for k in keys})


def publish(output,work,plan,state,snapshot):
    from .power_study_report import render
    rows=[];inputs={};adaptations={};battles=0;references={};task_files={}
    for ctx in plan['contexts']:
        folder=work/'tasks'/ctx['id'];payload=load_task(folder,state['run_id'])
        if payload is None:raise ValueError('Incomplete study cannot publish')
        for mode in payload['results'].values():rows.extend(mode['effects'])
        for name,value in payload['inputs'].items():
            if name in inputs and inputs[name]!=value:raise ValueError('Mixed source versions')
            inputs[name]=value
        for a in payload['adaptations']:adaptations[fingerprint(a)]=a
        references[ctx['id']]=payload['references'];battles+=payload['battles']
        task_files[ctx['id']]=read(folder/'COMMITTED.json')
    summaries,strata,items=summarize(rows)
    unusual=outliers(rows)
    # Source/UI/tool checks precede the final directory rename. Partial files
    # stay in staging and cannot masquerade as a completed report.
    report={'schema_version':2,'status':'COMPLETE_HOST_STUDY','run_id':state['run_id'],
        'design_id':state['design_id'],'source_id':snapshot.snapshot_id,'config':plan['config'],
        'reference_run':state.get('reference_run'),'reference_run_id':state.get('reference_run_id'),
        'reference_sha':state.get('reference_sha'),'tool_hashes':state['tools'],'battle_count':battles,
        'context_count':len(plan['contexts']),'build_count':sum(len(c['builds']) for c in plan['contexts']),
        'contrast_count':len(rows),'catalog_counts':plan['catalog_counts'],'skipped':plan['skipped'],
        'summary':summaries,'strata':strata,'items':items,'outliers':unusual,
        'coverage':{'identified_contrasts':sum(r['identified'] for r in rows),'planned_contrasts':len(rows),
                    'contexts':[{'id':c['id'],'promotion':c['promotion'],'style':c['style'],
                    'profile':c['profile'],'background_count':c['background_count'],'builds':len(c['builds'])} for c in plan['contexts']]},
        'inputs':inputs,'adaptations':list(adaptations.values()),'native_msw_verified':False,
        'weighting':'Equal eligible promotion/style strata, equal contexts, equal repeats/items within context',
        'evidence':'STRATIFIED_HOST_SAMPLE_NOT_UNIVERSAL_BALANCE',
        'limitations':['명시된 통제 모집단의 표본 평균이며 실제 유저 분포·모든 조합의 전수 평균이 아님.',
            '원본 전투 함수를 호스트 PvP에 사용. PARTY 전용 능력 조건은 양쪽 캐릭터에 허용. Maker 동등성 미인증.',
            '등가 점수는 각 조건의 고정 상대 사다리 50% 교차점. 기준 밖·평탄한 곡선은 산정 보류.',
            '평균은 해금 조건을 만족한 성장 단계에서만 계산. 등급·개수별 대상 단계와 식별 비율을 함께 비교.',
            '전투 승패가 바뀌지 않은 작은 효과는 0으로 측정될 수 있음. 0은 가치가 없다는 증거가 아님.',
            '95% 구간은 조건 및 짝지은 시드 재표집. 구조적 모델 오차·모든 상성의 정확성을 보장하지 않음.',
            '같은 레벨 무기 2종은 반복되는 양자 격차로 표시. 어느 쪽이 목표값인지는 기획 판단 필요.',
            '탐험·경제·획득 난이도는 제외. 이상치는 수치 조정 확정이 아닌 후속 변경안 재대전 후보.']}
    html=render(report)
    snapshot.verify()
    if tool_hashes()!=state['tools']:raise ValueError('Study code changed; final report not published')
    output=Path(output)
    if output.exists():raise ValueError('Output already exists')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.power-stage-',dir=output.parent) as temporary:
        stage=Path(temporary)/'report';stage.mkdir()
        write(stage/'report.json',report);write(stage/'plan.json',plan);write(stage/'references.json',references)
        (stage/'index.html').write_text(html,encoding='utf-8')
        csv_write(stage/'averages.csv',summaries);csv_write(stage/'strata.csv',strata)
        csv_write(stage/'items.csv',items);csv_write(stage/'outliers.csv',[r for r in unusual if r['status']!='NOT_REPEATED'])
        csv_write(stage/'contrasts.csv',rows)
        with gzip.open(stage/'matches.jsonl.gz','wt',encoding='utf-8') as target:
            for ctx in plan['contexts']:
                with gzip.open(work/'tasks'/ctx['id']/'matches.jsonl.gz','rt',encoding='utf-8') as source:
                    for line in source:target.write(line)
        with zipfile.ZipFile(stage/'input_sources.zip','w',zipfile.ZIP_DEFLATED) as archive:
            for name in inputs:archive.write(snapshot.root/name,name)
        snapshot.verify()
        if tool_hashes()!=state['tools']:raise ValueError('Study code changed before publication')
        if state.get('reference_run'):
            baseline=verified_report(state['reference_run'])
            if baseline['run_id']!=state['reference_run_id'] or sha(Path(state['reference_run'])/'references.json')!=state['reference_sha']:
                raise ValueError('Baseline references changed during candidate execution')
        integrity={p.name:sha(p) for p in stage.iterdir() if p.is_file()}
        write(stage/'COMMITTED.json',{'run_id':state['run_id'],'files':integrity})
        os.replace(stage,output)
    return report


def verified_report(folder):
    folder=Path(folder);commit=read(folder/'COMMITTED.json')
    for name,value in commit['files'].items():
        if Path(name).name!=name or sha(folder/name)!=value:raise ValueError('Published artifact changed')
    r=read(folder/'report.json')
    if r['run_id']!=commit['run_id']:raise ValueError('Published identity mismatch')
    return r


def run_study(source_root,output,work,config,*,workers=2,resume=False,max_contexts=None,snapshot_path=None,reference_run=None):
    validate_config(config)
    if type(workers)is not int or not 1<=workers<=4:raise ValueError('workers must be 1..4')
    if Path(output).exists():raise ValueError('Use a new output directory')
    work=Path(work).resolve();state_path=work/'state.json'
    if state_path.exists():
        if not resume:raise ValueError('Existing work requires --resume')
        state=read(state_path)
        if fingerprint({k:v for k,v in state.items() if k!='run_id'})!=state['run_id']:raise ValueError('Study state identity changed')
        if state['config']!=config or state['tools']!=tool_hashes():raise ValueError('Resume config/code mismatch')
        snapshot=CatalogSnapshot(state['snapshot']);plan=read(work/'plan.json')
        if snapshot.snapshot_id!=state['source_id']:raise ValueError('Resume source identity mismatch')
        if fingerprint(plan)!=state['design_id']:raise ValueError('Study plan changed')
        if state.get('reference_run')!=(str(Path(reference_run).resolve()) if reference_run else None):raise ValueError('Reference resume mismatch')
    else:
        if resume:raise ValueError('No study to resume')
        work.mkdir(parents=True,exist_ok=True)
        snapshot=CatalogSnapshot(snapshot_path) if snapshot_path else CatalogSnapshot.capture(source_root,work/'inputs')
        host=PowerHost(snapshot.root,verify_each_snapshot=False)
        plan=Designer(host,config).plan();host.verify()
        state={'config':config,'snapshot':str(snapshot.root),'source_id':snapshot.snapshot_id,
            'tools':tool_hashes(),'design_id':fingerprint(plan),
            'reference_run':str(Path(reference_run).resolve()) if reference_run else None}
        if reference_run:
            baseline=verified_report(reference_run)
            state['reference_run_id']=baseline['run_id']
            state['reference_sha']=sha(Path(reference_run)/'references.json')
        state['run_id']=fingerprint(state)
        write(work/'plan.json',plan);write(state_path,state)
    refs={}
    if reference_run:
        baseline=verified_report(reference_run)
        if baseline['run_id']!=state['reference_run_id'] or sha(Path(reference_run)/'references.json')!=state['reference_sha']:raise ValueError('Baseline changed since study creation')
        if baseline['design_id']!=state['design_id'] or baseline['tool_hashes']!=state['tools']:raise ValueError('Candidate design/tool mismatch')
        refs=read(Path(reference_run)/'references.json')
    pending=[];completed=0
    for ctx in plan['contexts']:
        if load_task(work/'tasks'/ctx['id'],state['run_id']) is not None:completed+=1
        else:pending.append(ctx)
    if max_contexts is not None:
        if type(max_contexts)is not int or max_contexts<1:raise ValueError('max-contexts must be positive')
        pending=pending[:max_contexts]
    expected=sum(len(c['builds']) for c in plan['contexts'])*len(config['modes'])*len(config['seeds'])*len(config['scales'])*4
    print(f"{len(plan['contexts'])} contexts / {sum(len(c['builds']) for c in plan['contexts'])} builds / {expected} planned battles; {completed} reused",flush=True)
    arguments=[(str(snapshot.root),c,config,str(work/'tasks'/c['id']),state['run_id'],refs.get(c['id'])) for c in pending]
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(task_worker,a):a[1]['id'] for a in arguments}
        while futures:
            done,_=cf.wait(futures,timeout=15,return_when=cf.FIRST_COMPLETED)
            if not done:print(f'Running: {completed}/{len(plan["contexts"])} contexts complete',flush=True)
            for f in done:
                info=f.result();futures.pop(f);completed+=1
                print(f"{completed}/{len(plan['contexts'])}: {info['context']} / {info['battles']} battles",flush=True)
    if completed<len(plan['contexts']):
        print('INCOMPLETE: checkpoints saved; resume with identical config/work. No final report published.',flush=True)
        return {'status':'INCOMPLETE','completed_contexts':completed}
    report=publish(output,work,plan,state,snapshot)
    print(f"COMPLETE {report['battle_count']} battles: {Path(output)/'index.html'}",flush=True)
    return report


def compare(baseline_folder,candidate_folder,output):
    a,b=verified_report(baseline_folder),verified_report(candidate_folder)
    if a['design_id']!=b['design_id'] or a['tool_hashes']!=b['tool_hashes']:raise ValueError('Comparison design/tool mismatch')
    if b['reference_run']!=str(Path(baseline_folder).resolve()):raise ValueError('Candidate must use --reference-run baseline (frozen opponents/calibration)')
    if b['reference_run_id']!=a['run_id'] or b['reference_sha']!=sha(Path(baseline_folder)/'references.json'):raise ValueError('Baseline identity changed')
    key=lambda r:(r['mode'],r['kind'],r['dimension'])
    previous={key(r):r for r in a['summary']};rows=[]
    for r in b['summary']:
        old=previous[key(r)]
        rows.append({'mode':r['mode'],'kind':r['kind'],'dimension':r['dimension'],
            'before':old['mean_points'],'after':r['mean_points'],
            'delta':None if old['mean_points'] is None or r['mean_points'] is None else r['mean_points']-old['mean_points'],
            'before_coverage':old['coverage'],'after_coverage':r['coverage'],
            'score_delta_pp_change':r['score_delta_pp']-old['score_delta_pp']})
    out=Path(output)
    if out.exists():raise ValueError('Comparison output must be new')
    out.mkdir(parents=True)
    write(out/'comparison.json',{'status':'PAIRED_DESIGN_COMPARISON_NOT_AUTO_APPLIED','baseline':a['run_id'],'candidate':b['run_id'],'rows':rows})
    csv_write(out/'comparison.csv',rows)
    old_items={(r['mode'],r['kind'],r['key']):r for r in a['items']};item_changes=[]
    for r in b['items']:
        old=old_items[(r['mode'],r['kind'],r['key'])]
        item_changes.append({'key':r['key'],'label':r['label'],'mode':r['mode'],'kind':r['kind'],
            'before':old['mean_points'],'after':r['mean_points'],
            'delta':None if old['mean_points'] is None or r['mean_points'] is None else r['mean_points']-old['mean_points'],
            'before_coverage':old['coverage'],'after_coverage':r['coverage']})
    csv_write(out/'item_changes.csv',item_changes)
    old_outliers={(r['kind'],r['key']):r for r in a['outliers']};changes=[]
    for r in b['outliers']:
        old=old_outliers[(r['kind'],r['key'])]
        changes.append({'key':r['key'],'label':r['label'],'kind':r['kind'],
            'before_status':old['status'],'after_status':r['status'],
            'before_modes':old['modes'],'after_modes':r['modes']})
    csv_write(out/'outlier_changes.csv',changes)
    return rows


def main():
    parser=argparse.ArgumentParser(description='다중 조합 전투력 연구: 합법 장착·짝비교·재개·반복 이상치')
    sub=parser.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run');run.add_argument('--out',type=Path,required=True)
    run.add_argument('--work',type=Path,required=True,help='프로젝트 밖 체크포인트/입력 폴더')
    run.add_argument('--source-root',type=Path,default=ROOT);run.add_argument('--snapshot',type=Path)
    run.add_argument('--config',type=Path);run.add_argument('--workers',type=int,default=2)
    run.add_argument('--resume',action='store_true');run.add_argument('--max-contexts',type=int)
    run.add_argument('--reference-run',type=Path)
    cfg=sub.add_parser('config');cfg.add_argument('--out',type=Path,required=True)
    cmp=sub.add_parser('compare');cmp.add_argument('--baseline',type=Path,required=True)
    cmp.add_argument('--candidate',type=Path,required=True);cmp.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.command=='config':
        if args.out.exists():raise ValueError('Config output exists')
        write(args.out,default_config());return
    if args.command=='compare':compare(args.baseline,args.candidate,args.out);return
    config=read(args.config) if args.config else default_config()
    run_study(args.source_root,args.out,args.work,config,workers=args.workers,resume=args.resume,
        max_contexts=args.max_contexts,snapshot_path=args.snapshot,reference_run=args.reference_run)


if __name__=='__main__':main()
