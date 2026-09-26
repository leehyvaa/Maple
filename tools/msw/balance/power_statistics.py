"""Paired seed resampling, context-weighted effects and persistent peer gaps."""
from __future__ import annotations
import math
import statistics as st
from collections import defaultdict
from .power_sampling import seeded
from .power_simulator import equivalent_power

BOOTSTRAPS=200


def mean(values):
    return st.mean(values) if values else None


def quantile(values,q):
    if not values:return None
    values=sorted(values);p=(len(values)-1)*q;i=int(p)
    return values[i]+(values[min(i+1,len(values)-1)]-values[i])*(p-i)


def identify(powers,curves):
    rates=[st.mean(x) for x in zip(*curves)]
    if max(rates)-min(rates)<.05:
        return None,'FLAT_CURVE'
    value,status,_=equivalent_power(powers,rates)
    return value,status


def arm_estimates(arms,powers,context_id,mode):
    n=len(next(iter(arms.values()))['curves'])
    rng=seeded(510,'seed-bootstrap:'+context_id+str(mode))
    draws=[[rng.randrange(n) for _ in range(n)] for _ in range(BOOTSTRAPS)]
    for arm in arms.values():
        arm['power'],arm['identification']=identify(powers,arm['curves'])
        arm['bootstrap']=[identify(powers,[arm['curves'][i] for i in sample])[0] for sample in draws]


def effect_rows(context,arms,mode):
    result=[]
    for e in context['effects']:
        terms=[(arms[key],coefficient) for key,coefficient in e['terms']]
        valid=all(arm['power'] is not None for arm,_ in terms)
        value=sum(arm['power']*coefficient for arm,coefficient in terms)/e['units'] if valid else None
        boot=[]
        for i in range(BOOTSTRAPS):
            boot.append(sum(arm['bootstrap'][i]*coefficient for arm,coefficient in terms)/e['units']
                        if all(arm['bootstrap'][i] is not None for arm,_ in terms) else None)
        result.append({**e,'mode':f'{mode}v{mode}','promotion':context['promotion'],'style':context['style'],
            'profile':context['profile'],'background_count':context['background_count'],
            'points':value,'bootstrap':boot,
            'current_points':sum(arm['current_power']*coefficient for arm,coefficient in terms)/e['units'],
            'score_delta_pp':100*sum(st.mean(v for curve in arm['curves'] for v in curve)*coefficient for arm,coefficient in terms),
            'identified':valid})
    return result


def aggregate(rows,key):
    """Equal promotion/style strata, equal contexts within strata, then repeats.

    Multiple items or shuffled chains in one context are not independent samples.
    Unidentified arms remain in coverage denominators and never become zero.
    """
    contexts=defaultdict(list)
    for row in rows:contexts[row['context_id']].append(row)
    reduced=[]
    for cid,group in contexts.items():
        known=[r for r in group if r['points'] is not None]
        reduced.append({'context_id':cid,'stratum':(group[0]['promotion'],group[0]['style']),
            'value':mean([r['points'] for r in known]),
            'boot':[mean([r['bootstrap'][i] for r in group if r['bootstrap'][i] is not None]) for i in range(BOOTSTRAPS)],
            'score':st.mean(r['score_delta_pp'] for r in group),
            'current':st.mean(r['current_points'] for r in group)})
    strata=defaultdict(list)
    for c in reduced:strata[c['stratum']].append(c)
    values=[c['value'] for c in reduced if c['value'] is not None]
    avg=mean([st.mean(c['value'] for c in cells if c['value'] is not None)
              for cells in strata.values() if any(c['value'] is not None for c in cells)])
    rng=seeded(811,key);boots=[]
    for _ in range(BOOTSTRAPS):
        cell_means=[]
        for cells in strata.values():
            selected=[rng.choice(cells) for _ in cells]
            estimates=[c['boot'][rng.randrange(BOOTSTRAPS)] for c in selected]
            if any(v is None for v in estimates):break
            cell_means.append(st.mean(estimates))
        if len(cell_means)==len(strata):boots.append(st.mean(cell_means))
    interval=[quantile(boots,.025),quantile(boots,.975)] if len(boots)>=.9*BOOTSTRAPS else None
    coverage=sum(r['points'] is not None for r in rows)/len(rows)
    return {'mean_points':avg,'median_context_points':mean(values) if len(values)==1 else (st.median(values) if values else None),
        'p10':quantile(values,.1),'p90':quantile(values,.9),'ci95':interval,
        'bootstrap_identified_fraction':len(boots)/BOOTSTRAPS,
        'contexts':len(contexts),'identified_contexts':len(values),'observations':len(rows),
        'coverage':coverage,'promotions':sorted({r['promotion'] for r in rows}),
        'profiles':sorted({r['profile'] for r in rows}),
        'current_points':st.mean(st.mean(c['current'] for c in cells) for cells in strata.values()),
        'score_delta_pp':st.mean(st.mean(c['score'] for c in cells) for cells in strata.values()),
        'positive_fraction':mean([v>0 for v in values]),'negative_fraction':mean([v<0 for v in values]),
        'zero_fraction':mean([v==0 for v in values]),
        'status':'ESTIMATED' if coverage>=.8 and interval is not None else 'LOW_COVERAGE'}


def summarize(rows):
    groups=defaultdict(list);items=defaultdict(list);stratified=defaultdict(list)
    for r in rows:
        dimension=r.get('stat',r['grade'])
        if r['kind']=='stat':dimension=r['key']
        key=(r['mode'],r['kind'],dimension)
        groups[key].append(r)
        stratified[key+(str(r['promotion']),r['style'])].append(r)
        if r['kind'] in ('weapon','skill','unique','synergy'):
            items[(r['mode'],r['kind'],r['key'])].append(r)
    summaries=[]
    for key,group in groups.items():
        summaries.append({'mode':key[0],'kind':key[1],'dimension':key[2],**aggregate(group,str(key))})
    strata=[]
    for key,group in stratified.items():
        strata.append({'mode':key[0],'kind':key[1],'dimension':key[2],'promotion':int(key[3]),'style':key[4],
                       **aggregate(group,str(key))})
    item_rows=[]
    for key,group in items.items():
        item_rows.append({'mode':key[0],'kind':key[1],'key':key[2],'grade':group[0]['grade'],
                          'label':group[0]['label'],**aggregate(group,str(key))})
    return summaries,strata,item_rows


def outliers(rows):
    peer_groups=defaultdict(list)
    for r in rows:
        if r['kind'] in ('weapon','skill','unique'):
            peer_groups[(r['context_id'],r['mode'],r['kind'],r['grade'])].append(r)
    residuals=defaultdict(list)
    for group in peer_groups.values():
        for r in group:
            peers=[p for p in group if p['key']!=r['key']]
            if not peers:continue
            known=[p for p in peers if p['points'] is not None]
            row=dict(r)
            peer_mean=mean([p['points'] for p in known])
            row['peer_mean']=peer_mean;row['peer_count']=len(peers)
            row['points']=r['points']-peer_mean if r['points'] is not None and len(known)==len(peers) else None
            row['bootstrap']=[r['bootstrap'][i]-st.mean(p['bootstrap'][i] for p in peers)
                if r['bootstrap'][i] is not None and all(p['bootstrap'][i] is not None for p in peers) else None
                for i in range(BOOTSTRAPS)]
            residuals[(r['mode'],r['kind'],r['key'])].append(row)
    by_item=defaultdict(list)
    for (mode,kind,key),group in residuals.items():
        result=aggregate(group,'peer:'+mode+key)
        avg=result['mean_points'];ci=result['ci95']
        peers=mean([r['peer_mean'] for r in group if r['peer_mean'] is not None])
        threshold=max(20,abs(peers or 0)*.25)
        share=result['positive_fraction'] if (avg or 0)>0 else result['negative_fraction']
        repeated=(result['contexts']>=6 and result['coverage']>=.8 and ci is not None
                  and (ci[0]>0 or ci[1]<0) and (share or 0)>=.8 and abs(avg or 0)>=threshold)
        by_item[(kind,key)].append({'mode':mode,**result,'peer_mean_points':peers,'threshold':threshold,
            'direction_share':share,'peer_count_min':min(r['peer_count'] for r in group),
            'direction':'HIGH' if (avg or 0)>0 else 'LOW','repeated':repeated,
            'label':group[0]['label'],'grade':group[0]['grade']})
    results=[]
    for (kind,key),modes in by_item.items():
        flagged=[r for r in modes if r['repeated']]
        if not flagged:status='NOT_REPEATED'
        elif len(flagged)==2 and flagged[0]['direction']==flagged[1]['direction']:status='CROSS_MODE_REPEATED'
        else:status='CONTEXT_DEPENDENT'
        results.append({'kind':kind,'key':key,'label':modes[0]['label'],'grade':modes[0]['grade'],
            'status':status,'modes':modes,'comparison':'PAIRWISE' if min(r['peer_count_min'] for r in modes)==1 else 'GRADE_PEERS',
            'suggested_test_pct':(-5 if flagged[0]['direction']=='HIGH' else 5) if flagged else None,
            'recommendation_status':'RETEST_REQUIRED_NOT_APPLIED'})
    return results
