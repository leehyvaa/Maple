"""Bounded numeric skill tuning with immutable arenas and seed partitions.

Skill identities, hit/stack/target counts, geometry, activation conditions and
enabled mechanics are fixed. Cooldown bounds are always relative to the original
catalog, never compounded from the previous iteration. No game files are written.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, copy, hashlib, json, math, random, statistics as st, time
from pathlib import Path
from .power_balance_design import BalanceDesign
from .power_balance_measure import CapacityMeter, digest, bootstrap_ci, stripped_build
from .power_calibration_host import CalibrationHost
from .power_sampling import stats_for
from .power_skill_quick import install_inspection_boundary, packages_for
from .power_skill_survey import SurveyDesign
from .power_unique_stage_compare import save

STATE={}
MECHANIC_KEYS={'hits','targets','count','maxStacks','stacks','charges','radius','range','cells','kind','op','passive','element','damageType',
 'thresholdBp','hpThresholdBp','coldMax','pressureMax','comboMax','echoEvery','echoCount','chargeMax','stackMax','harvestMin',
 'spreadTargets','spreadStacks','shatterTargets','linkTargets','finishTargets','openingMp','falloffBp','rangeBonus','secondaryColdEnabled',
 'allowFullHpRefresh','markCapEnabled','pullEnabled','minimum','instant','projectile','homing','shape','primaryOnly'}
DAMAGE_KEYS={'coefficientBp','damageBp','breakBp','hitBp','dotBp','ambushBp','echoBp','cloneBp','explodeBp','pressureDamageBp',
 'fieldBp','shatterBp','harvestBp','replayBp','reflectBp','releaseBp','damagePerMpBp','fallbackBp','dischargeBp'}
RATE_KEYS={'rateBp','bp','hpBp','healBp','shieldBp','attackBp','reduceBp','reductionBp','defenseBp','dodgeBp','moveBp','damageCapBp',
 'missingHpBp','capHpBp','healHpBp','healMagicBp','regenHpBp','hpBonusBp','hasteBp','auraBp','lifestealBp','overhealBp',
 'shieldCapBp','storeBp','weakenBp','healReductionBp','markBp','pierceBp','pressureBp','comboHasteBp','boostBp','chanceBp',
 'slowBp','stanceReductionBp','refundBp','afterBp','stackBp','cooldownRateBp','maxMpBp','forcedCriticalBp'}

def compact(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))

def strength_paths(target):
    parameters=json.loads(target['row']['parametersJson'])
    body=parameters.get('v2',parameters)
    prefix=('v2',) if 'v2' in parameters else ()
    paths=[]
    def visit(node,path=()):
        if isinstance(node,list):
            for i,child in enumerate(node):visit(child,path+(i,))
        elif isinstance(node,dict):
            for key,value in node.items():
                if key in MECHANIC_KEYS:continue
                if isinstance(value,(dict,list)):visit(value,path+(key,));continue
                if not isinstance(value,(int,float)) or isinstance(value,bool) or value==0:continue
                if key=='hpBp' and node.get('op')=='EXECUTE':continue
                if key=='bp' and node.get('op')=='STAT' and node.get('field')=='rangeCells':continue
                if key in DAMAGE_KEYS or key in RATE_KEYS or (key=='amount' and node.get('op') in ('MANA_GAIN','MANA_DRAIN')) or (path and path[-1]=='stats' and key in STATE['contract']['statFields'] and key!='rangeCells'):
                    if target['kind']=='unique' and key not in STATE['contract']['unique'][target.get('family',target['row']['familyId'])]['fields']:continue
                    paths.append(prefix+path+(key,))
    visit(body)
    if not paths:
        def duration(node,path=()):
            if isinstance(node,list):
                for i,child in enumerate(node):duration(child,path+(i,))
            elif isinstance(node,dict):
                if node.get('op') in ('CONTROL','MANA_STOP','ERODE_DEFENSE','EXTEND_DEBUFF','COOLDOWN'):
                    for key in ('sec','seconds'):
                        if node.get(key,0):paths.append(prefix+path+(key,))
                for key,child in node.items():
                    if isinstance(child,(dict,list)):duration(child,path+(key,))
        duration(body)
    return paths

def get_path(value,path):
    for key in path:value=value[key]
    return value

def put_path(value,path,new):
    for key in path[:-1]:value=value[key]
    value[path[-1]]=new

def numeric_candidate(target,original,factor=1,cd_factor=1,duration_factor=1):
    row=copy.deepcopy(target['row']);p=json.loads(row['parametersJson']);op=json.loads(original['parametersJson'])
    for path in strength_paths(target):
        value=get_path(p,path);key=path[-1]
        if target['kind']=='unique':
            field=STATE['contract']['unique'][row['familyId']]['fields'][key]
            lo,hi=field.get('min',0),field.get('max',10000)
        else:
            lo,hi=(-8000,8000) if value<0 else (1,100000 if key in DAMAGE_KEYS else 8000)
            if key in ('healMagicBp','capHpBp','hpBp','shieldBp'):hi=20000
            if key in ('sec','seconds'):lo,hi=(-5,-.1) if value<0 else (.1,5)
            if key=='amount':lo,hi=.05,3
            if key=='forcedCriticalBp':lo,hi=10000,30000
        new=max(lo,min(hi,round(value*factor,2) if key in ('sec','seconds','amount') else round(value*factor)))
        if value>0:new=max(.05 if key=='amount' else .1 if key in ('sec','seconds') else 1,new)
        if value<0:new=min(-.1 if key in ('sec','seconds') else -1,new)
        put_path(p,path,new)
    if target['kind']=='slot':
        v=p['v2'];ov=op['v2'];original_cd=float(original['cooldownSec'])
        if original_cd>0:
            cd=round(max(original_cd*.5,min(original_cd*2,float(row['cooldownSec'])*cd_factor)),2)
            row['cooldownSec']=str(cd).removesuffix('.0');p['cooldownSec']=cd
            if 'cooldownSec' in v or cd!=original_cd:v['cooldownSec']=cd
        if v.get('passive')=='LAST_STAND' and duration_factor!=1:
            v['sec']=round(max(.1,min(ov['sec']*2,v['sec']*duration_factor)),2)
    elif 'cooldownSec' in p and op.get('cooldownSec',0)>0:
        p['cooldownSec']=round(max(op['cooldownSec']*.5,min(op['cooldownSec']*2,p['cooldownSec']*cd_factor)),2)
    # The mirrored legacy coefficient is provenance; keep it synchronized.
    if 'v2' in p:p['coefficientBp']=p['v2']['coefficientBp']
    row['parametersJson']=compact(p)
    assert_preserved(original,row,target['kind'])
    return row

def assert_preserved(original,row,kind):
    a,b=json.loads(original['parametersJson']),json.loads(row['parametersJson'])
    def check(x,y,path=()):
        if isinstance(x,dict):
            for key,value in x.items():
                if key in MECHANIC_KEYS:
                    if y.get(key)!=value:raise ValueError('Mechanic changed: '+str(path+(key,)))
                elif isinstance(value,(dict,list)):check(value,y[key],path+(key,))
                elif value==0 and y.get(key)!=0:raise ValueError('Disabled numeric mechanic enabled: '+str(path+(key,)))
        elif isinstance(x,list):
            if len(x)!=len(y):raise ValueError('Operation graph changed')
            for i,value in enumerate(x):check(value,y[i],path+(i,))
    check(a,b)
    if kind=='slot':
        cd=float(original['cooldownSec']);now=float(row['cooldownSec'])
        if cd==0 and now!=0 or cd>0 and not cd*.5-1e-8<=now<=cd*2+1e-8:raise ValueError('Cooldown outside original 2x bounds')
    elif a.get('cooldownSec',0)>0 and not a['cooldownSec']*.5<=b['cooldownSec']<=a['cooldownSec']*2:
        raise ValueError('Unique cooldown outside original 2x bounds')
    for key in ('skillId','stageSkillId','grade','kind','selector','stage','familyId','behaviorKey','activationMode'):
        if key in original and original[key]!=row[key]:raise ValueError('Identity or activation changed: '+key)

class ArenaDesign(SurveyDesign):
    def pair(self,target,style,budget,package='solo',host=None):
        host=host or self.host;b=arena_build(style,budget)
        target_slot=None
        if target['kind']=='slot':
            b=self.designer.place(b,target['id'])
            if b is None:raise ValueError('No legal target slot')
            target_slot=next(k for k,v in b['character']['skillSlots'].items() if v==target['id'])
        if package!='solo':
            family,supports=self.packages[package]
            if target['kind']!='unique':
                identifier=f'unique_v2_{family}_s3'
                b['character'].update(uniqueSkillId=identifier,uniqueSkillLevel=5,equippedUniqueSkillId=identifier)
            for suffix in supports:
                identifier='skill_monster_'+suffix
                if identifier==target['id']:continue
                placed=self.designer.place(b,identifier)
                if placed is not None:b=placed
        treatment,control=copy.deepcopy(b),copy.deepcopy(b)
        if target['kind']=='slot':control['character']['skillSlots'][target_slot]=''
        else:treatment['character'].update(uniqueSkillId=target['id'],equippedUniqueSkillId=target['id'],uniqueSkillLevel=5)
        return host.freeze(treatment,omit_unique=target['kind']!='unique' and package=='solo'),host.freeze(control,omit_unique=target['kind']=='unique' or package=='solo')

def arena_build(style,budget):
    b=stripped_build(style,budget);b['character']['stats']=stats_for(budget,'survivor')
    b['equipment']['weapon']='wp_sword_1302000' if style=='physical' else 'wp_staff_1382000'
    return b

def install_arena_boundary(host):
    """No replay payload in a numeric bench; keep Proc and all combat writes."""
    install_inspection_boundary(host)
    host.load('HeadlessCombatResultLogic')['PushCue']=host.lua.eval('function(self,cues,cue) end')
    host.adaptations.append({'script':'HeadlessCombatResultLogic','method':'PushCue','purpose':'numeric measurement without replay recording'})

def initialize(source,cache,rows_file,original_file,identity,seeds,budgets,locked_file=None):
    meter=CapacityMeter(source,cache);install_arena_boundary(meter.host)
    # Capture end-state for actual activity diagnostics without touching combat.
    meter.host.lua.execute('local run=_HeadlessCombatLogic.RunBattleTickLoop; _HeadlessCombatLogic.RunBattleTickLoop=function(self,state) powerBalanceLastState=state; return run(self,state) end')
    rows=json.loads(Path(rows_file).read_text(encoding='utf-8'));original=json.loads(Path(original_file).read_text(encoding='utf-8'))
    overrides={'MonsterSkillData':[r for identifier,r in rows.items() if identifier.startswith('skill_monster_')],
               'UniqueSkillEvolutionData':[r for identifier,r in rows.items() if identifier.startswith('unique_v2_')]}
    host=CalibrationHost(source,row_overrides=overrides);install_arena_boundary(host)
    design=ArenaDesign(host);base_design=ArenaDesign(meter.host)
    meter.refs={};meter.reference_specs={};meter.companions={}
    for style in ('physical','magic'):
        for budget in budgets:
            context=f'{style}-{budget}';builds=[]
            for index,factor in enumerate((.9,1,1.1,1)):
                enemy=style if index in (0,2) else 'magic' if style=='physical' else 'physical'
                b=arena_build(enemy,max(1,round(budget*factor)))
                if index in (1,3) and enemy=='physical':b['equipment']['weapon']='wp_bow_1452000'
                if index==1:b=base_design.designer.place(b,'skill_monster_mon_fire_boar')
                if index==2:
                    b=base_design.designer.place(b,'skill_monster_mon_forest_mix_golem')
                    b['character'].update(uniqueSkillId='unique_v2_vitality_s3',equippedUniqueSkillId='unique_v2_vitality_s3',uniqueSkillLevel=5)
                if index==3:
                    b=base_design.designer.place(b,'skill_monster_mon_evil_eye')
                    b['character'].update(uniqueSkillId='unique_v2_venom_s3',equippedUniqueSkillId='unique_v2_venom_s3',uniqueSkillLevel=5)
                if b is None:raise ValueError('Illegal arena reference')
                builds.append(b)
            meter.refs[context]=[meter.host.freeze(b,omit_unique=i<2) for i,b in enumerate(builds)]
            meter.reference_specs[context]=builds
            companions=[]
            for enemy,skill in [('physical','skill_monster_mon_drake'),('magic','skill_monster_mon_lava_fire_bomb_elite')]:
                b=base_design.designer.place(arena_build(enemy,budget),skill)
                companions.append(meter.host.freeze(b,omit_unique=True))
            meter.companions[context]=companions
    meter.source_id=digest([meter.source_id,'skill-arena-v2-rival-classification',meter.reference_specs,meter.companions,
                           hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
    STATE.update(meter=meter,host=host,design=design,source=Path(source),cache=Path(cache),rows=rows,original=original,
                 identity=identity,seeds=seeds,budgets=budgets,contract=json.loads((Path(__file__).resolve().parents[3]/'schemas/skill_effect_contract.json').read_text()),
                 locked=json.loads(Path(locked_file).read_text()) if locked_file else {})
    STATE['targets']={t['id']:t for t in design.targets if t['kind'] in ('slot','unique')}

def evaluate(target,row=None):
    meter,design=STATE['meter'],STATE['design'];host=STATE['host']
    if row is not None:
        rows=copy.deepcopy(STATE['rows']);rows[target['id']]=row
        host=CalibrationHost(STATE['source'],row_overrides={
            'MonsterSkillData':[r for i,r in rows.items() if i.startswith('skill_monster_')],
            'UniqueSkillEvolutionData':[r for i,r in rows.items() if i.startswith('unique_v2_')]})
        install_arena_boundary(host)
    results={};mode_summaries={}
    for mode in (1,3):
        locked=STATE['locked'].get(target['id'],{}).get(str(mode))
        names=tuple(dict.fromkeys(('solo',locked))) if locked else packages_for(target,design)
        packages={}
        for package in names:
            pairs=[];health_blocks=[0.0]*len(STATE['seeds']);win_blocks=[0.0]*len(STATE['seeds'])
            for style in ('physical','magic'):
                for budget in STATE['budgets']:
                    context=f'{style}-{budget}';a,b=design.pair(target,style,budget,package,host)
                    ta=meter.curve(a,context,STATE['seeds'],mode);co=meter.curve(b,context,STATE['seeds'],mode)
                    for i in range(len(health_blocks)):
                        health_blocks[i]+=100*st.mean(x[i]['margin']-y[i]['margin'] for x,y in zip(ta['blocks'],co['blocks']))
                        win_blocks[i]+=ta['seed_scores_pp'][i]-co['seed_scores_pp'][i]
                    pairs.append({'context':context,'treatment':ta,'control':co,'equipped_skills':a['skillSlots']})
            divisor=2*len(STATE['budgets']);health_blocks=[v/divisor for v in health_blocks];win_blocks=[v/divisor for v in win_blocks]
            packages[package]={'health_blocks':health_blocks,'win_blocks':win_blocks,'health_score':st.mean(health_blocks),'pairs':pairs}
        selected=locked or max(names,key=lambda n:packages[n]['health_score'])
        solo,high=packages['solo']['health_blocks'],packages[selected]['health_blocks']
        raw=[.7*a+.3*b for a,b in zip(solo,high)]
        ci=bootstrap_ci([b-a for a,b in zip(solo,high)],500)
        reproduced=selected=='solo' or ci is not None and ci[0]>0
        accepted=raw if not locked or reproduced or len(STATE['seeds'])<20 else solo
        wins=[.7*a+.3*b for a,b in zip(packages['solo']['win_blocks'],packages[selected]['win_blocks'])]
        results[str(mode)]={'packages':packages,'selected':selected,'raw_blocks':raw,'blocks':accepted,'win_blocks':wins,
                            'high_reproduced':reproduced,'synergy_gain_ci95':ci}
        mode_summaries[str(mode)]=st.mean(accepted)
    blocks=[st.mean(results[str(m)]['blocks'][i] for m in (1,3)) for i in range(len(STATE['seeds']))]
    raw=[st.mean(results[str(m)]['raw_blocks'][i] for m in (1,3)) for i in range(len(STATE['seeds']))]
    result={'score':st.mean(blocks),'raw_score':st.mean(raw),'score_1v1':mode_summaries['1'],'score_3v3':mode_summaries['3'],
            'win_contribution_pp':st.mean(v for r in results.values() for v in r['win_blocks']),
            'score_blocks':blocks,'ci95':bootstrap_ci(blocks,500),'selected':{m:r['selected'] for m,r in results.items()},
            'high_reproduced':all(r['high_reproduced'] for r in results.values()),'modes':results}
    host.verify();meter.host.verify()
    return result

def job(identifier,phase,work,targets_file=None,max_trials=10):
    path=Path(work)/'results'/(identifier+'.json')
    if path.exists():
        result=json.loads(path.read_text())
        if result['identity']!=STATE['identity']:raise ValueError('Mixed stage identity')
        return result['summary']
    target=STATE['targets'][identifier];meter=STATE['meter'];start=time.monotonic();before=meter.new_battles;reused=meter.reused_battles
    base=evaluate(target);row=target['row'];trials=[];status='MEASURED'
    desired=None
    if phase=='fit':
        targets=json.loads(Path(targets_file).read_text());desired=targets[target['kind']][str(target['tier'])]
        if desired is None:status='NO_POSITIVE_FIXED_GRADE_TARGET'
        elif abs(base['score']/desired-1)<=.2:status='WITHIN_20_UNCHANGED'
        else:
            candidates=[(1,1,1)]
            direction=2 if base['score']<desired else .5
            candidates += [(v,1,1) for v in ((2,4,8,.5,.25) if direction==2 else (.5,.25,.125,2,4))]
            candidates += [(1,.5 if direction==2 else 2,1),(2 if direction==2 else .5,.5 if direction==2 else 2,1)]
            if json.loads(row['parametersJson']).get('v2',{}).get('passive')=='LAST_STAND':candidates +=[(1,1,.5),(1,1,.25)]
            tried={digest(row)};best=(abs(base['score']-desired),row,base,1)
            trials.append({'factor':1,'cd_factor':1,'score':base['score']})
            for factor,cd,duration in candidates[1:max_trials]:
                candidate=numeric_candidate(target,STATE['original'][identifier],factor,cd,duration)
                fingerprint=digest(candidate)
                if fingerprint in tried:continue
                tried.add(fingerprint)
                try:measured=evaluate(target,candidate)
                except Exception as exc:
                    trials.append({'factor':factor,'cd_factor':cd,'duration_factor':duration,'invalid':repr(exc)});continue
                error=abs(measured['score']-desired);trials.append({'factor':factor,'cd_factor':cd,'duration_factor':duration,'score':measured['score']})
                if error<best[0]:best=(error,candidate,measured,factor)
                if error<=desired*.12:break
                amplitude=[t for t in trials if 'score' in t and t.get('cd_factor',1)==1 and t.get('duration_factor',1)==1]
                if any(a['score']<desired<b['score'] and a['factor']<b['factor'] for a in amplitude for b in amplitude):break
            # Interpolate only within a measured amplitude bracket, retaining
            # nonmonotone outcomes as observations instead of assuming inversion.
            valid=[t for t in trials if 'score'in t and t.get('cd_factor',1)==1 and t.get('duration_factor',1)==1]
            for _ in range(3):
                low=[t for t in valid if t['score']<desired];high=[t for t in valid if t['score']>desired]
                if not low or not high or best[0]<=desired*.12:break
                brackets=[(a,b) for a in low for b in high if a['factor']<b['factor']]
                if not brackets:break
                a,b=min(brackets,key=lambda pair:(pair[1]['factor']-pair[0]['factor'],abs(pair[0]['score']-desired)+abs(pair[1]['score']-desired)))
                factor=(a['factor']+b['factor'])/2
                candidate=numeric_candidate(target,STATE['original'][identifier],factor)
                for clipped in range(4):
                    if digest(candidate) not in tried:break
                    factor=(factor+b['factor'])/2
                    candidate=numeric_candidate(target,STATE['original'][identifier],factor)
                if digest(candidate) in tried:break
                tried.add(digest(candidate));measured=evaluate(target,candidate)
                trial={'factor':factor,'cd_factor':1,'score':measured['score']};valid.append(trial);trials.append(trial)
                error=abs(measured['score']-desired)
                if error<best[0]:best=(error,candidate,measured,factor)
            _,row,base,_=best
            status='WITHIN_20_CANDIDATE' if abs(base['score']/desired-1)<=.2 else 'NUMERIC_LIMIT_OR_CONDITIONAL_EFFECT'
    summary={'id':identifier,'name':target['label'],'kind':target['kind'],'tier':target['tier'],
             'score':base['score'],'raw_score':base['raw_score'],'score_1v1':base['score_1v1'],'score_3v3':base['score_3v3'],
             'win_contribution_pp':base['win_contribution_pp'],'ci95':base['ci95'],'selected':base['selected'],
             'high_reproduced':base['high_reproduced'],'target':desired,'deviation_percent':100*(base['score']/desired-1) if desired else None,
             'status':status,'new_battles':meter.new_battles-before,'cache_reuses':meter.reused_battles-reused,'seconds':time.monotonic()-start}
    save(path,{'identity':STATE['identity'],'target_definition':target,'row':row,'summary':summary,'measured':base,'trials':trials})
    return summary

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--rows',type=Path,required=True);p.add_argument('--original',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--phase',choices=('measure','fit','validate'),required=True);p.add_argument('--targets',type=Path);p.add_argument('--locked',type=Path)
    p.add_argument('--seeds',type=int,nargs='+',required=True);p.add_argument('--budgets',type=int,nargs='+',default=[20]);p.add_argument('--workers',type=int,default=8)
    p.add_argument('--max-trials',type=int,default=10);p.add_argument('--ids',nargs='*')
    a=p.parse_args();root=Path(__file__).resolve().parents[3]
    if a.work.resolve().is_relative_to(root) or not 1<=a.workers<=8:raise SystemExit('External work folder and 1-8 workers required')
    if a.phase=='fit' and not a.targets:raise SystemExit('Fixed original target file required')
    plan={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()}
    plan.update(rows_hash=hashlib.sha256(a.rows.read_bytes()).hexdigest(),tool_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    identity=digest(plan);manifest=a.work/'manifest.json'
    if manifest.exists() and json.loads(manifest.read_text())['identity']!=identity:raise SystemExit('Stage inputs changed')
    save(manifest,{'identity':identity,**plan})
    initialize(a.source,a.cache,a.rows,a.original,identity,a.seeds,a.budgets,a.locked)
    targets=[t for t in STATE['targets'].values() if not a.ids or t['id'] in a.ids]
    save(a.work/'reference-population.json',{'opponents':STATE['meter'].reference_specs,'companions':STATE['meter'].companions})
    STATE['meter'].close();errors=[];done=0;started=time.monotonic()
    save(a.work/'progress.json',{'status':'RUNNING','completed':0,'expected':len(targets),'errors':[]})
    with cf.ProcessPoolExecutor(max_workers=a.workers,initializer=initialize,
        initargs=(a.source,a.cache,a.rows,a.original,identity,a.seeds,a.budgets,a.locked)) as pool:
        jobs={pool.submit(job,t['id'],a.phase,a.work,a.targets,a.max_trials):t['id'] for t in targets}
        for future in cf.as_completed(jobs):
            try:result=future.result();done+=1;print(json.dumps({'completed':done,'expected':len(targets),**result},ensure_ascii=False),flush=True)
            except Exception as exc:errors.append({'id':jobs[future],'error':repr(exc)});print(json.dumps(errors[-1]),flush=True)
            save(a.work/'progress.json',{'status':'RUNNING','completed':done,'expected':len(targets),'elapsed_seconds':time.monotonic()-started,'errors':errors})
    save(a.work/'progress.json',{'status':'COMPLETE' if not errors else 'FAILED','completed':done,'expected':len(targets),'elapsed_seconds':time.monotonic()-started,'errors':errors})
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
