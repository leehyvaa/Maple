"""Deterministic, legal, paired experiments over explicit context strata."""
from __future__ import annotations
import copy
import hashlib
import random
from collections import defaultdict

from .catalog_snapshot import canonical
from .power_simulator import STATS, GRADES, base_build


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def seeded(seed, key):
    return random.Random(int(fingerprint([seed, key])[:16], 16))


def set_skills(build, slots):
    out=copy.deepcopy(build)
    out['character']['skillSlots']={f'slot{i}':slots.get(f'slot{i}','') for i in range(1,6)}
    return out


def stats_for(mean, profile):
    weights={
        'balanced':[1,1,1,1,1,1], 'strength':[2.2,.8,.4,1.2,.8,.6],
        'intellect':[.4,.8,2.2,.8,1.2,.6], 'survivor':[.8,.7,.7,2.2,1,.6],
        'skirmisher':[.8,1.8,.6,.7,1.3,.8],
    }[profile]
    # Hold the total stat budget constant across distributions.
    values=[max(1,int(mean*w)) for w in weights]
    values[weights.index(max(weights))]+=6*mean-sum(values)
    return dict(zip(STATS,values))


class Designer:
    def __init__(self, host, config):
        self.host,self.config=host,config
        self.skills=[r for r in host.rows('MonsterSkillData') if r['acquisitionEnabled']=='true']
        self.weapons=[r for r in host.rows('EquipmentCatalogData')
                      if r['enabled']=='true' and r['slot']=='WEAPON' and r['dropEnabled']=='true']
        self.uniques=[r for r in host.rows('UniqueSkillEvolutionData') if r['enabled']=='true']
        self.grades={r['skillId']:r['grade'] for r in self.skills}
        self.weapon_map={(r['damageType'],int(r['level'])):r['templateId'] for r in self.weapons}
        self.families=sorted({r['familyId'] for r in self.uniques})
        self.skipped=[]

    def place(self, build, skill_id):
        c=build['character']
        for index in range(1,c['promotion']+2):
            slot=f'slot{index}'
            if c['skillSlots'].get(slot): continue
            result=self.host.call('SkillLoadoutPolicyLogic','CanPlaceSkill',c,skill_id,slot,{})
            if result['ok']:
                result_build=copy.deepcopy(build)
                result_build['character']['skillSlots'][slot]=skill_id
                return result_build
        return None

    def fill(self, build, count, key, excluded=()):
        result=copy.deepcopy(build)
        pool=[r['skillId'] for r in self.skills if r['skillId'] not in excluded]
        seeded(self.config['design_seed'],key).shuffle(pool)
        for skill in pool:
            if sum(bool(v) for v in result['character']['skillSlots'].values())>=count: break
            placed=self.place(result,skill)
            if placed is not None: result=placed
        if sum(bool(v) for v in result['character']['skillSlots'].values())!=count:
            raise ValueError(f'Unable to construct legal {count}-skill loadout: {key}')
        return result

    def contexts(self):
        contexts=[]
        profiles=['balanced','strength','intellect','survivor','skirmisher']
        for stage in self.config['promotions']:
            for style_index,style in enumerate(('physical','magic')):
                for replica in range(self.config['replicas']):
                    key=f'p{stage}-{style}-r{replica}'
                    profile=profiles[(stage+replica+style_index*2)%len(profiles)]
                    b=base_build(style,8+stage*5)
                    b['character'].update(level=10,promotion=stage,
                        stats=stats_for(8+stage*5,profile),uniqueSkillLevel=stage+1)
                    family=self.families[(stage*3+replica+style_index)%len(self.families)]
                    b['character']['uniqueSkillId']=f'unique_v2_{family}_s{stage+1}'
                    level=1+(stage*2+replica*3+style_index)%10
                    b['equipment']['weapon']=self.weapon_map[('physical' if style=='physical' else 'magic',level)]
                    background_count=(stage+replica)%max(1,stage+1)
                    populated=self.fill(b,background_count,key)
                    companions=[]
                    for i in range(2):
                        friend=copy.deepcopy(b)
                        friend['character']['stats']=stats_for(8+stage*5,profiles[(stage+replica+i+2)%5])
                        friend['equipment']['weapon']=self.weapon_map[('magic' if i else 'physical',level)]
                        companions.append(self.fill(friend,min(stage+1,1+replica),key+f':friend{i}'))
                    contexts.append({'id':key,'promotion':stage,'style':style,'profile':profile,
                        'replica':replica,'background_count':background_count,'weapon_level':level,
                        'base':populated,'empty':b,'companions':companions})
        return contexts

    def pick_contexts(self, contexts, key, allowed=lambda c:True):
        # Round-robin across promotion/style strata before taking more replicas.
        buckets=defaultdict(list)
        for c in contexts:
            if allowed(c): buckets[(c['promotion'],c['style'])].append(c)
        rng=seeded(self.config['design_seed'],key)
        keys=list(buckets);rng.shuffle(keys)
        for rows in buckets.values(): rng.shuffle(rows)
        ordered=[]
        while any(buckets.values()):
            for k in keys:
                if buckets[k]: ordered.append(buckets[k].pop())
        return {c['id'] for c in ordered[:self.config['item_contexts']]}

    def plan(self):
        contexts=self.contexts()
        grade_contexts={g:self.pick_contexts(contexts,'grade:'+g,
            lambda c,g=g:g!='ULTIMATE' or c['promotion']==4) for g in GRADES}
        weapon_contexts=self.pick_contexts(contexts,'weapons')
        unique_contexts={s:self.pick_contexts(contexts,'unique:'+str(s),lambda c,s=s:c['promotion']>=s-1)
                         for s in range(1,6)}
        for ctx in contexts:
            builds={};effects=[]
            def store(b):
                key=fingerprint(b)[:24]
                builds.setdefault(key,b)
                return key
            def contrast(kind,key,label,grade,terms,units=1,**extra):
                effects.append({'id':f'{ctx["id"]}:{kind}:{key}', 'context_id':ctx['id'],
                    'kind':kind,'key':key,'label':label,'grade':str(grade),'units':units,
                    'terms':[[store(b),coefficient] for b,coefficient in terms],**extra})
            base=ctx['base']
            for stat in STATS:
                for step in self.config['stat_steps']:
                    b=copy.deepcopy(base);b['character']['stats'][stat]+=step
                    contrast('stat',f'{stat}:{step}',stat.upper(),str(step),[(b,1),(base,-1)],step,stat=stat)
            if ctx['id'] in weapon_contexts:
                unarmed=copy.deepcopy(base);unarmed['equipment'].pop('weapon')
                previous={}
                for row in sorted(self.weapons,key=lambda r:(r['damageType'],int(r['level']))):
                    b=copy.deepcopy(base);b['equipment']['weapon']=row['templateId']
                    contrast('weapon',row['templateId'],row['displayName'],row['level'],[(b,1),(unarmed,-1)],
                        item_type=row['damageType'])
                    before=previous.get(row['damageType'],unarmed)
                    contrast('weapon_step',f'{row["damageType"]}:{row["level"]}',f'무기 Lv.{row["level"]}',row['level'],
                        [(b,1),(before,-1)],item_type=row['damageType'])
                    previous[row['damageType']]=b
            for row in self.skills:
                if ctx['id'] not in grade_contexts[row['grade']]: continue
                empty=self.fill(ctx['empty'],ctx['background_count'],ctx['id']+':skillbase',excluded=(row['skillId'],))
                b=self.place(empty,row['skillId'])
                # Reserve the only slot supporting this grade/kind when necessary.
                if b is None:
                    empty=copy.deepcopy(ctx['empty']); b=self.place(empty,row['skillId'])
                    if b is not None:
                        b=self.fill(b,ctx['background_count']+1,ctx['id']+':reserved',excluded=())
                        empty=copy.deepcopy(b)
                        empty['character']['skillSlots']={k:('' if v==row['skillId'] else v) for k,v in b['character']['skillSlots'].items()}
                if b is None:
                    self.skipped.append({'context':ctx['id'],'skill':row['skillId'],'reason':'NO_LEGAL_SLOT'})
                    continue
                contrast('skill',row['skillId'],row['displayName'],row['grade'],[(b,1),(empty,-1)])
            for row in self.uniques:
                stage=int(row['stage'])
                if ctx['id'] not in unique_contexts[stage]: continue
                b=copy.deepcopy(base)
                b['character'].update(uniqueSkillId=row['stageSkillId'],uniqueSkillLevel=ctx['promotion']+1,
                    equippedUniqueSkillId=row['stageSkillId'])
                contrast('unique',row['stageSkillId'],row['displayName'],GRADES[stage-1],[(b,1),(base,-1)])
                if stage>1:
                    before=copy.deepcopy(b)
                    before['character']['equippedUniqueSkillId']=f'unique_v2_{row["familyId"]}_s{stage-1}'
                    contrast('unique_step',row['stageSkillId'],row['displayName'],GRADES[stage-1],[(b,1),(before,-1)])
            for chain in range(self.config['chains']):
                empty=ctx['empty'];previous=empty
                order=[r['skillId'] for r in self.skills]
                seeded(self.config['design_seed'],ctx['id']+f':chain{chain}').shuffle(order)
                count=0
                for skill in order:
                    b=self.place(previous,skill)
                    if b is None: continue
                    count+=1
                    contrast('count_step',f'{count}:{chain}',f'{count-1} → {count}개',str(count),[(b,1),(previous,-1)],chain=chain,count=count)
                    contrast('count_total',f'{count}:{chain}',f'스킬 {count}개',str(count),[(b,1),(empty,-1)],chain=chain,count=count)
                    previous=b
                    if count==ctx['promotion']+1: break
            # Four matched arms measure interaction instead of attributing the
            # combined gain to both skills independently.
            if ctx['promotion']>=1:
                # Reuse the same candidate pairs across growth stages and both
                # attack styles, while replicas contribute different pairs.
                rng=seeded(self.config['design_seed'],f'interactions:r{ctx["replica"]}')
                candidates=[r['skillId'] for r in self.skills if r['grade']!='ULTIMATE']
                rng.shuffle(candidates);made=0
                for a,b_id in zip(candidates[::2],candidates[1::2]):
                    zero=ctx['empty'];a_build=self.place(zero,a);b_build=self.place(zero,b_id)
                    both=self.place(a_build,b_id) if a_build is not None else None
                    if a_build is None or b_build is None or both is None: continue
                    # Keep B's slot identical in B and AB: slot order is part of treatment.
                    b_build=set_skills(zero,{k:v for k,v in both['character']['skillSlots'].items() if v==b_id})
                    contrast('synergy',f'{a}+{b_id}',f'{a} + {b_id}','PAIR',
                        [(both,1),(a_build,-1),(b_build,-1),(zero,1)],skills=[a,b_id])
                    made+=1
                    if made>=self.config['synergy_pairs']: break
            ctx['builds'],ctx['effects']=builds,effects
        return {'schema_version':2,'config':self.config,'contexts':contexts,'skipped':self.skipped,
            'catalog_counts':{'weapons':len(self.weapons),'skills':len(self.skills),'unique_stages':len(self.uniques)}}


def default_config(**kwargs):
    return {'design_seed':260926,'promotions':[0,1,2,3,4],'replicas':3,'item_contexts':8,
            'chains':3,'synergy_pairs':6,'stat_steps':[1,5],
            'scales':[.35,.65,1.,1.6,2.8],'seeds':list(range(2701,2709)),
            'modes':[1,3],**kwargs}
