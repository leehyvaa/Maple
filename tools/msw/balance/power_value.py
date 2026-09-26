"""Standalone and held-out synergy valuation, using the existing authored host.

Training selects one support package. Independent validation measures its marginal
value. No score or balance changes are applied to the game.
"""
from __future__ import annotations
import argparse
import copy
import concurrent.futures as cf
import gzip
import json
import os
import statistics as st
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from .catalog_snapshot import CatalogSnapshot, canonical
from .power_host import PowerHost
from .power_sampling import Designer, fingerprint, seeded, set_skills, stats_for
from .power_simulator import base_build, STATS, GRADES
from .power_statistics import identify, aggregate, outliers, quantile
from .power_study import ROOT, read, write, sha, csv_write, checked_snapshot, tool_hashes

FAMILIES={'vitality':'생명','bulwark':'철벽','flurry':'연격','ignition':'점화','frost':'서리',
          'lightning':'전격','venom':'맹독','shadow':'그림자','gravity':'중력','resonance':'공명'}


def configuration():
    return {'design_seed':260927,'stat_budgets':[10,20,30], 'modes':[1,3],
            'train_seeds':[3701,3702], 'validation_seeds':[4801,4802,4803,4804],
            'scales':[.1,.25,.5,1.,2.,4.,8.], 'candidates':4,'support_skills':2,
            'solo_weight':.7,'high_weight':.3,'bootstraps':200}


def validate_config(c):
    if set(c)!=set(configuration()): raise ValueError('Configuration keys mismatch')
    if c['solo_weight']!=.7 or c['high_weight']!=.3: raise ValueError('Authorized weighting is 70/30')
    if not c['stat_budgets'] or any(type(v)is not int or not 5<=v<=80 for v in c['stat_budgets']):raise ValueError('stat_budgets')
    if len(set(c['stat_budgets']))!=len(c['stat_budgets']):raise ValueError('duplicate budgets')
    if not c['modes'] or not set(c['modes'])<={1,3}:raise ValueError('modes')
    for key in ('train_seeds','validation_seeds'):
        if len(c[key])<2 or len(set(c[key]))!=len(c[key]) or any(type(v)is not int or not 0<v<2**30 for v in c[key]):raise ValueError(key)
    if set(c['train_seeds'])&set(c['validation_seeds']):raise ValueError('Training and validation seeds overlap')
    if c['scales']!=sorted(set(c['scales'])) or len(c['scales'])<3 or min(c['scales'])<.05 or max(c['scales'])>16:raise ValueError('scales')
    if not 2<=c['candidates']<=12 or not 1<=c['support_skills']<=3 or c['bootstraps']!=200:raise ValueError('sampling bounds')


def version_hashes():
    return tool_hashes()|{p:sha(Path(__file__).with_name(p)) for p in ('power_value.py','power_value_report.py','catalog_snapshot.py')}


class ValueDesigner:
    def __init__(self,host,config):
        self.host,self.config=host,config
        self.d=Designer(host,{'design_seed':config['design_seed']})
        self.skill_map={r['skillId']:r for r in self.d.skills}

    def targets(self):
        targets=[]
        def add(kind,key,label,grade,**extra):
            targets.append(dict(kind=kind,key=key,label=label,grade=str(grade),units=1,**extra))
        for stat in STATS:
            for step in (1,5):
                add('stat',f'{stat}:{step}',stat.upper(),str(step),stat=stat,step=step)
                targets[-1]['units']=step
        for row in self.d.weapons:
            add('weapon',row['templateId'],row['displayName'],row['level'],item_type=row['damageType'])
            add('weapon_step',row['templateId'],row['displayName'],row['level'],item_type=row['damageType'])
        for row in self.d.skills:
            add('skill',row['skillId'],row['displayName'],row['grade'],synergy=row['synergy'])
        for row in self.d.uniques:
            add('unique',row['stageSkillId'],row['displayName'],GRADES[int(row['stage'])-1],family=row['familyId'],stage=int(row['stage']))
            if int(row['stage'])>1:
                add('unique_step',row['stageSkillId'],row['displayName'],GRADES[int(row['stage'])-1],family=row['familyId'],stage=int(row['stage']))
        for n in range(1,6):
            for chain in range(2):
                for kind in ('count_total','count_step'):
                    add(kind,f'{n}:{chain}',f'슬롯 {n}개 / 순서 {chain+1}',str(n),count=n,chain=chain)
        return targets

    def equipped_unique(self,b,family,stage):
        b=copy.deepcopy(b)
        sid=f'unique_v2_{family}_s{stage}'
        b['character'].update(uniqueSkillId=sid,uniqueSkillLevel=5,equippedUniqueSkillId=sid)
        return b

    def pair(self,base,target,ctx):
        """Return exact treatment/control terms; every control keeps support fixed."""
        b=copy.deepcopy(base);kind=target['kind']
        if kind=='stat':
            b['character']['stats'][target['stat']]+=target['step']
            return [(b,1),(base,-1)]
        if kind in ('weapon','weapon_step'):
            b['equipment']['weapon']=target['key']
            before=copy.deepcopy(base);before['equipment'].pop('weapon',None)
            if kind=='weapon_step' and int(target['grade'])>1:
                before['equipment']['weapon']=self.d.weapon_map[target['item_type'],int(target['grade'])-1]
            return [(b,1),(before,-1)]
        if kind=='skill':
            b=self.d.place(base,target['key'])
            if b is None:raise ValueError('Target slot was not reserved')
            return [(b,1),(base,-1)]
        if kind.startswith('unique'):
            b=self.equipped_unique(b,target['family'],target['stage'])
            if kind=='unique_step':
                return [(b,1),(self.equipped_unique(base,target['family'],target['stage']-1),-1)]
            # A legal character must have an innate skill. The comparison is an
            # equally weighted mandatory stage-1 reference, never a fake absence.
            return [(b,1)]+[(self.equipped_unique(base,f,1),-1/len(self.d.families)) for f in self.d.families]
        if kind.startswith('count'):
            b=set_skills(b,{})
            chain=[]
            for i in range(1,target['count']+1):
                b=self.d.fill(b,i,ctx['id']+f':count:{target["chain"]}')
                chain.append(copy.deepcopy(b))
            return [(b,1),(chain[-2] if kind=='count_step' and target['count']>1 else set_skills(base,{}),-1)]
        raise ValueError(kind)

    def support(self,base,target,ctx,index):
        preferred=[f for f,word in FAMILIES.items() if word in target.get('synergy','')]
        if target.get('family'):preferred=[target['family']]
        families=preferred+[f for f in self.d.families if f not in preferred]
        family=families[index%len(families)]
        b=copy.deepcopy(base)
        if not target['kind'].startswith('unique'):
            b=self.equipped_unique(b,family,4)
        if target['kind'].startswith('count'):
            # Full five-skill builds leave no spare slot. Synergy comes from an
            # innate skill and a different distribution at the same stat budget.
            profile=['survivor','strength','intellect','skirmisher'][index%4]
            b['character']['stats']=stats_for(ctx['stat_budget'],profile)
            return b,{'family':family,'profile':profile,'support_ids':[]}
        # Reserve the target's exact legal slot before placing the support skills.
        reserved=self.d.place(b,target['key']) if target['kind']=='skill' else b
        if reserved is None:raise ValueError('Target cannot be placed')
        rows=list(self.d.skills)
        rng=seeded(self.config['design_seed'],ctx['id']+f':package:{family}:{index}')
        rng.shuffle(rows)
        rows.sort(key=lambda r:FAMILIES.get(family,'__') not in r['synergy'])
        used=[]
        for row in rows:
            if row['skillId']==target['key']:continue
            trial=self.d.place(reserved,row['skillId'])
            if trial is not None:
                reserved=trial;used.append(row['skillId'])
                if len(used)==self.config['support_skills']:break
        if len(used)!=self.config['support_skills']:raise ValueError('Insufficient legal supports')
        if target['kind']=='skill':
            reserved['character']['skillSlots']={k:('' if v==target['key'] else v) for k,v in reserved['character']['skillSlots'].items()}
        return reserved,{'family':family,'profile':'balanced','support_ids':used}

    def plan(self):
        targets=self.targets();contexts=[]
        for budget in self.config['stat_budgets']:
            for style in ('physical','magic'):
                base=base_build(style,budget)
                base['character'].update(level=10,promotion=4)
                base=self.equipped_unique(base,'vitality',1)
                base['equipment']['weapon']=self.d.weapon_map[style,5]
                ctx={'id':f'b{budget}-{style}','stat_budget':budget,'style':style,'promotion':4,
                     'base':base,'builds':{},'experiments':[]}
                def terms(raw):
                    result=[]
                    for b,coef in raw:
                        key=fingerprint(b)[:24];ctx['builds'].setdefault(key,b);result.append([key,coef])
                    return result
                for target in targets:
                    solo=terms(self.pair(base,target,ctx));candidates=[]
                    for i in range(self.config['candidates']):
                        support,meta=self.support(base,target,ctx,i)
                        candidates.append({'index':i,**meta,'terms':terms(self.pair(support,target,ctx))})
                    ctx['experiments'].append({**target,'solo':solo,'candidates':candidates})
                contexts.append(ctx)
        self.host.verify()
        return {'schema_version':3,'config':self.config,'contexts':contexts,'targets':targets,
                'catalog_counts':{'weapons':len(self.d.weapons),'skills':len(self.d.skills),'unique_stages':len(self.d.uniques)}}


def choose_candidate(candidates,estimates,units):
    ranked=[]
    for c in candidates:
        if all(estimates[k] is not None for k,_ in c['terms']):
            ranked.append((sum(estimates[k]*v for k,v in c['terms'])/units,-c['index'],c))
    return max(ranked,key=lambda x:x[:2])[2] if ranked else None


def contrast(terms,arms,units,bootstrap=None):
    values=[(arms[k]['power'] if bootstrap is None else arms[k]['bootstrap'][bootstrap],v) for k,v in terms]
    if any(v is None for v,_ in values):return None
    return sum(v*c for v,c in values)/units


def blended(solo,high):
    return None if solo is None or high is None else .7*solo+.3*high


def references(host,ctx,config,designer):
    anchors=[];powers=[]
    for scale in config['scales']:
        row=[]
        for style in ('physical','magic'):
            b=copy.deepcopy(ctx['base'])
            if scale<=.25:
                b['equipment'].pop('weapon',None)
            else:
                level=1 if scale<1 else (5 if scale<=2 else 10)
                b['equipment']['weapon']=designer.d.weapon_map[style,level]
            b['character']['stats']={k:max(1,round(v*scale)) for k,v in b['character']['stats'].items()}
            row.append(checked_snapshot(host,b))
        anchors.append(row);powers.append(st.mean(s['power'] for s in row))
    if powers!=sorted(set(powers)):raise ValueError('Reference powers must strictly increase')
    companions=[]
    for style in ('physical','magic'):
        b=copy.deepcopy(ctx['base']);b['equipment']['weapon']=designer.d.weapon_map[style,5]
        companions.append(checked_snapshot(host,b))
    return {'anchors':anchors,'powers':powers,'companions':companions}


def run_context(args):
    source,ctx,config,folder,run_id=args
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    host=PowerHost(Path(source),verify_each_snapshot=False)
    designer=ValueDesigner(host,config);refs=references(host,ctx,config,designer)
    snapshots={k:checked_snapshot(host,b) for k,b in ctx['builds'].items()}
    payload={'run_id':run_id,'context':ctx['id'],'references':refs,'modes':{},'battles':0}
    with gzip.open(folder/'matches.jsonl.gz','wt',encoding='utf-8') as journal:
        def run_arms(keys,mode,phase):
            arms={};seeds=config['train_seeds' if phase=='train' else 'validation_seeds']
            for key in sorted(keys):
                curves=[]
                for seed in seeds:
                    actual=int(fingerprint([ctx['id'],seed])[:8],16)%2147483646+1
                    curve=[]
                    for level,opponents in enumerate(refs['anchors']):
                        scores=[]
                        for oi,opponent in enumerate(opponents):
                            for side in (0,1):
                                left,right=(snapshots[key],opponent) if side==0 else (opponent,snapshots[key])
                                result=host.duel(left,right,actual,mode,refs['companions'])
                                score=result['score'] if side==0 else 1-result['score']
                                unit=next(u for u in result['units'] if u['id']==('C01' if side==0 else 'R01'))
                                m={'context':ctx['id'],'build':key,'mode':mode,'phase':phase,'seed':seed,'actual_seed':actual,
                                   'level':level,'opponent':oi,'side':side,'score':score,'draw':result['draw'],'ticks':result['endTick'],
                                   'rng_draws':result['rngDraws'],'damage':unit['damage'],'healing':unit['healing'],'hp':unit['hp'],'casts':unit['casts']}
                                journal.write(canonical(m)+'\n');scores.append(score);payload['battles']+=1
                        curve.append(st.mean(scores))
                    curves.append(curve)
                power,status=identify(refs['powers'],curves)
                arms[key]={'power':power,'identification':status,'curves':curves,'current_power':snapshots[key]['power']}
                host.lua.gccollect()
            return arms
        for mode in config['modes']:
            train_keys={k for e in ctx['experiments'] for terms in [e['solo']]+[c['terms'] for c in e['candidates']] for k,_ in terms}
            train=run_arms(train_keys,mode,'train')
            estimates={k:v['power'] for k,v in train.items()}
            selections={e['kind']+':'+e['key']:choose_candidate(
                [{'index':-1,'family':'vitality','profile':'balanced','support_ids':[],
                  'selection_kind':'SOLO_FALLBACK','terms':e['solo']}]+e['candidates'],estimates,e['units']) for e in ctx['experiments']}
            write(folder/f'selection-{mode}.json',{'run_id':run_id,'selections':selections})
            validation_keys={k for e in ctx['experiments'] for k,_ in e['solo']}
            validation_keys.update(k for c in selections.values() if c for k,_ in c['terms'])
            valid=run_arms(validation_keys,mode,'validation')
            rng=seeded(640,ctx['id']+str(mode));n=len(config['validation_seeds'])
            draws=[[rng.randrange(n) for _ in range(n)] for _ in range(config['bootstraps'])]
            for arm in valid.values():
                arm['bootstrap']=[identify(refs['powers'],[arm['curves'][i] for i in draw])[0] for draw in draws]
            rows=[]
            for e in ctx['experiments']:
                chosen=selections[e['kind']+':'+e['key']]
                solo=contrast(e['solo'],valid,e['units'])
                high=contrast(chosen['terms'],valid,e['units']) if chosen else None
                sb=[contrast(e['solo'],valid,e['units'],i) for i in range(config['bootstraps'])]
                hb=[contrast(chosen['terms'],valid,e['units'],i) if chosen else None for i in range(config['bootstraps'])]
                interaction=[h-s for s,h in zip(sb,hb) if s is not None and h is not None]
                ci=[quantile(interaction,.025),quantile(interaction,.975)] if len(interaction)>=.9*config['bootstraps'] else None
                reproduced=bool(ci and ci[0]>0 and high is not None and solo is not None and high>solo)
                # No validation-time re-selection, clamping or substitution of the
                # winning support. A failed high remains visible and unapproved.
                rows.append({**{k:v for k,v in e.items() if k not in ('solo','candidates')},
                    'context_id':ctx['id'],'promotion':4,'stat_budget':ctx['stat_budget'],'style':ctx['style'],'profile':'balanced',
                    'mode':f'{mode}v{mode}','solo_points':solo,'high_points':high,'points':blended(solo,high),
                    'bootstrap':[blended(s,h) for s,h in zip(sb,hb)],'solo_bootstrap':sb,'high_bootstrap':hb,
                    'synergy_delta':None if solo is None or high is None else high-solo,'synergy_ci95':ci,'high_reproduced':reproduced,
                    'selected_support':chosen,'solo_fallback':chosen is not None and chosen['index']==-1,
                    'selection_train_points':None if chosen is None else sum(estimates[k]*v for k,v in chosen['terms'])/e['units'],
                    'score_delta_pp':100*sum(st.mean(v for curve in valid[k]['curves'] for v in curve)*coef for k,coef in e['solo']),
                    'current_points':sum(valid[k]['current_power']*coef for k,coef in e['solo'])/e['units'],
                    'identified':solo is not None and high is not None})
            payload['modes'][str(mode)]={'rows':rows,'training':train,'validation':valid}
            print(f"VALIDATED {ctx['id']} {mode}v{mode}: {payload['battles']} battles",flush=True)
    host.verify();payload['inputs']=host.inputs;payload['adaptations']=host.adaptations
    with gzip.open(folder/'result.json.gz','wt',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,allow_nan=False)
    names=['result.json.gz','matches.jsonl.gz']+[f'selection-{m}.json' for m in config['modes']]
    write(folder/'COMMITTED.json',{'run_id':run_id,'files':{n:sha(folder/n) for n in names}})
    return {'context':ctx['id'],'battles':payload['battles']}


def load_context(folder,run_id):
    p=Path(folder)/'COMMITTED.json'
    if not p.exists():return None
    commit=read(p)
    if commit['run_id']!=run_id:raise ValueError('Checkpoint identity mismatch')
    if any(sha(p.parent/n)!=h for n,h in commit['files'].items()):raise ValueError('Checkpoint changed')
    with gzip.open(p.parent/'result.json.gz','rt',encoding='utf-8') as f:result=json.load(f)
    if result['run_id']!=run_id:raise ValueError('Payload identity mismatch')
    return result


def summarize_values(rows):
    groups={};items={}
    for r in rows:
        dimension=r['key'] if r['kind']=='stat' else r['grade']
        groups.setdefault((r['mode'],r['kind'],dimension),[]).append(r)
        items.setdefault((r['mode'],r['kind'],r['key']),[]).append(r)
    def summary(group,key):
        components={}
        for name,point,boot in [('solo','solo_points','solo_bootstrap'),('high','high_points','high_bootstrap'),('weighted','points','bootstrap')]:
            projection=[{**r,'points':r[point],'bootstrap':r[boot]} for r in group]
            components[name]=aggregate(projection,key+name)
        valid=[r for r in group if r['identified']]
        confirmed=sum(r['high_reproduced'] for r in valid)
        fallback=sum(r['solo_fallback'] for r in valid)
        components['high_reproduced_fraction']=confirmed/len(group)
        components['high_reproduced_observations']=confirmed
        components['solo_fallback_fraction']=fallback/len(group)
        components['allocation_status']='REVIEWABLE' if components['weighted']['status']=='ESTIMATED' and confirmed+fallback>=.8*len(group) else 'PROVISIONAL_HIGH_NOT_REPRODUCED'
        return components
    summaries=[{'mode':m,'kind':k,'dimension':d,**summary(g,str((m,k,d)))} for (m,k,d),g in groups.items()]
    detail=[{'mode':m,'kind':k,'key':key,'label':g[0]['label'],'grade':g[0]['grade'],**summary(g,str((m,k,key)))} for (m,k,key),g in items.items()]
    candidates=outliers(rows)
    for candidate in candidates:
        for mode in candidate['modes']:
            group=items[mode['mode'],candidate['kind'],candidate['key']]
            mode['high_reproduced_fraction']=sum(r['high_reproduced'] for r in group)/len(group)
        candidate['allocation_basis']='70_PERCENT_SOLO_30_PERCENT_HELD_OUT_SELECTED_SUPPORT'
        candidate['high_reproduction_warning']=any(m['high_reproduced_fraction']<.8 for m in candidate['modes'])
    return summaries,detail,candidates


def publish(output,work,plan,state,snapshot):
    from .power_value_report import render, korean_report
    rows=[];inputs={};adaptations={};battles=0;references_by_context={}
    for ctx in plan['contexts']:
        payload=load_context(work/'tasks'/ctx['id'],state['run_id'])
        if payload is None:raise ValueError('Incomplete study')
        for mode in payload['modes'].values():rows.extend(mode['rows'])
        for name,h in payload['inputs'].items():
            if name in inputs and inputs[name]!=h:raise ValueError('Mixed inputs')
            inputs[name]=h
        for a in payload['adaptations']:adaptations[fingerprint(a)]=a
        battles+=payload['battles'];references_by_context[ctx['id']]=payload['references']
    summaries,items,unusual=summarize_values(rows)
    report={'schema_version':3,'status':'COMPLETE_HOST_VALUE_STUDY','run_id':state['run_id'],'source_id':snapshot.snapshot_id,
            'tool_hashes':state['tools'],'config':plan['config'],'battle_count':battles,'context_count':len(plan['contexts']),
            'candidate_build_count':sum(len(c['builds']) for c in plan['contexts']),'catalog_counts':plan['catalog_counts'],
            'summary':summaries,'items':items,'outliers':unusual,'context_rows':[{k:v for k,v in r.items() if 'bootstrap' not in k} for r in rows],
            'inputs':inputs,'adaptations':list(adaptations.values()),'native_msw_verified':False,
            'identified_rows':sum(r['identified'] for r in rows),'planned_rows':len(rows),
            'high_reproduced_rows':sum(r['high_reproduced'] for r in rows),
            'limitations':['단독은 추가 슬롯 스킬이 없는 최소 기준. 필수 고유 스킬은 생명 1단계로 고정.',
                '고유 스킬은 10계열 1단계 평균 대비 교체 기여. 절대 무고유 기준이 아님.',
                '모든 항목은 레벨 10·승급 4, 기본 스탯 예산 10/20/30 및 물리/마법에서 비교. 실제 성장 분포가 아님.',
                'DB 시너지 문구로 만든 제한된 후보 및 단독 기준 중 탐색 승자를 선택하고 별도 시드로 검증. 전 조합 최고점이 아님. 단독 기준이 선택되면 H=S이며 시너지 검출로 세지 않음.',
                '70:30 합산은 해당 항목의 조건별 추가 기여. 개별 점수를 합하면 시너지가 중복되므로 파티 총점 공식으로 직접 합산하지 않음.',
                '고점 재현 미충족과 산정 보류는 잠정치로 표시. 음수·0을 확정 밸런스 판정으로 사용하지 않음.',
                '95% 재표집 구간은 선택된 후보 조건부 구간. 탐색 전체의 선택 불확실성·다중 비교·모델 오차를 보장하지 않음.',
                '장착한 슬롯 스킬과 고유 스킬 시너지를 탐색하며 동료 구성 자체는 탐색하지 않음. 탐험·경제 가치는 제외.']}
    snapshot.verify()
    if state['tools']!=version_hashes():raise ValueError('Tool changed during run')
    output=Path(output)
    if output.exists():raise ValueError('Output exists')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.value-stage-',dir=output.parent) as temp:
        stage=Path(temp)/'report';stage.mkdir()
        write(stage/'report.json',report);write(stage/'plan.json',plan);write(stage/'references.json',references_by_context)
        csv_write(stage/'averages.csv',summaries);csv_write(stage/'items.csv',items)
        csv_write(stage/'outliers.csv',[x for x in unusual if x['status']!='NOT_REPEATED'])
        csv_write(stage/'contexts.csv',report['context_rows'])
        (stage/'index.html').write_text(render(report),encoding='utf-8')
        (stage/'REPORT_KO.md').write_text(korean_report(report),encoding='utf-8')
        with gzip.open(stage/'matches.jsonl.gz','wt',encoding='utf-8') as dst:
            for ctx in plan['contexts']:
                with gzip.open(work/'tasks'/ctx['id']/'matches.jsonl.gz','rt',encoding='utf-8') as src:
                    for line in src:dst.write(line)
        with zipfile.ZipFile(stage/'input_sources.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in inputs:z.write(snapshot.root/name,name)
        snapshot.verify()
        if state['tools']!=version_hashes():raise ValueError('Tool changed before publication')
        write(stage/'COMMITTED.json',{'run_id':state['run_id'],'files':{p.name:sha(p) for p in stage.iterdir()}})
        os.replace(stage,output)
    return report


def run(config,work,output,workers=4,resume=False,max_contexts=None):
    validate_config(config)
    if not 1<=workers<=4:raise ValueError('workers 1..4')
    work=Path(work).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('Use a new report folder')
    state_path=work/'state.json'
    if state_path.exists():
        if not resume:raise ValueError('Existing work requires --resume')
        state=read(state_path);plan=read(work/'plan.json');snapshot=CatalogSnapshot(state['snapshot'])
        if fingerprint({k:v for k,v in state.items() if k!='run_id'})!=state['run_id']:raise ValueError('State modified')
        if state['tools']!=version_hashes() or state['config']!=config or state['design_id']!=fingerprint(plan) or state['source_id']!=snapshot.snapshot_id:raise ValueError('Resume mismatch')
    else:
        if resume:raise ValueError('No checkpoint')
        work.mkdir(parents=True,exist_ok=True)
        snapshot=CatalogSnapshot.capture(ROOT,work/'inputs')
        host=PowerHost(snapshot.root,verify_each_snapshot=False)
        plan=ValueDesigner(host,config).plan()
        state={'config':config,'snapshot':str(snapshot.root),'source_id':snapshot.snapshot_id,'tools':version_hashes(),'design_id':fingerprint(plan)}
        state['run_id']=fingerprint(state);write(work/'plan.json',plan);write(state_path,state)
    todo=[c for c in plan['contexts'] if load_context(work/'tasks'/c['id'],state['run_id']) is None]
    complete=len(plan['contexts'])-len(todo)
    if max_contexts:todo=todo[:max_contexts]
    print(f"70/30 study: {len(plan['contexts'])} contexts, {len(plan['targets'])} targets, {sum(len(c['builds']) for c in plan['contexts'])} candidate builds; {complete} reused",flush=True)
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(run_context,(str(snapshot.root),c,config,str(work/'tasks'/c['id']),state['run_id'])):c['id'] for c in todo}
        while futures:
            done,_=cf.wait(futures,timeout=30,return_when=cf.FIRST_COMPLETED)
            if not done:print(f'Running {complete}/{len(plan["contexts"])} contexts',flush=True)
            for f in done:
                result=f.result();futures.pop(f);complete+=1;print(result,flush=True)
    if complete<len(plan['contexts']):return {'status':'INCOMPLETE','completed_contexts':complete}
    result=publish(output,work,plan,state,snapshot)
    print(f"COMPLETE: {result['battle_count']} battles; {output/'index.html'}",flush=True)
    return result


def main():
    p=argparse.ArgumentParser(description='단독 70% + 독립 검증 시너지 고점 30% 전투력 평가')
    p.add_argument('--config',type=Path);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);p.add_argument('--resume',action='store_true');p.add_argument('--max-contexts',type=int)
    a=p.parse_args();run(read(a.config) if a.config else configuration(),a.work,a.out,a.workers,a.resume,a.max_contexts)


if __name__=='__main__':main()
