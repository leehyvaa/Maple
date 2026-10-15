"""Current 3/4-node attrition, 6 NORMAL + 1 ELITE boss, and relative tier-boss calibration.

All encounters, skills, damage and 50ms battle ticks execute production mLua.
Host-only monster duels retag an authored monster unit as the left team without
widening character capability gates. Reference squads use authored growth states
and the production detached power scaler; they are controlled fixtures, not a
claim that every possible player build has the same clear probability.
"""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .monster_calibration import (CalibrationHost, party_for, build_encounter, battle,
                                  scale_monsters, GRADES, FULL_HP_BP)


def definition_signature(root, did, stage, *, monster_rows=None, rule_rows=None):
    data=Path(root)/'RootDesk/MyDesk/Data/Catalogs'
    def read(name):
        with (data/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))
    pool=[r for r in read('DungeonMonsterPoolData') if r['dungeonId']==did]
    ids={r['monsterId'] for r in pool if stage=='boss' or r['monsterRole']==('NORMAL' if stage=='normal' else 'BOSS')}
    if stage in ['hidden','dimensional']:
        name='DungeonHiddenBossPoolData' if stage=='hidden' else 'DungeonDimensionalBossPoolData'
        ids.update(r['monsterId'] for r in read(name) if r['dungeonId']==did)
    rules={r['ruleId']:r for r in (rule_rows if rule_rows is not None else read('CombatRuntimeRuleData'))}
    keys=['DUNGEON_MONSTER_STAT_BP_JSON','DUNGEON_ROLE_STAT_BP_JSON']
    # The boss yardstick includes one ordinary elite, whose damage is tuned independently.
    if stage=='boss':keys.append('DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON')
    if stage in ['hidden','dimensional']:keys.append('HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON' if stage=='hidden' else 'DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON')
    definitions=monster_rows if monster_rows is not None else read('MonsterFullData')
    payload={'monsters':sorted((r for r in definitions if r['monsterId'] in ids),key=lambda r:r['monsterId']),
             'maps':{key:json.loads(rules[key]['stringValue']).get(did) for key in keys}}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()


class AttritionHost(CalibrationHost):
    def __init__(self, root, initial):
        super().__init__(root, initial)
        tier={r['monsterId'] for r in self.rows('DungeonHiddenBossPoolData')+self.rows('DungeonDimensionalBossPoolData')}
        self.skills=[s for s in self.skills if s['monsterId'] not in tier and s['grade']!='ULTIMATE']
        self.stage_ids={(r['familyId'],int(r['stage'])):r['stageSkillId'] for r in self.rows('UniqueSkillEvolutionData')}

    def squad(self, state, *, seed=1, injury='NONE'):
        prior=self.initial
        self.initial=copy.deepcopy(prior)
        try:
            for char in self.initial['characters']['characters']:
                family=char['uniqueSkillId'].removeprefix('unique_v2_');stage=min(5,state['promotion']+1)
                char['uniqueSkillsByStage']={f'stage{i}':self.stage_ids[(family,i)] for i in range(1,stage+1)}
                char['equippedUniqueSkillId']=self.stage_ids[(family,stage)]
            return super().squad(state,seed=seed,injury=injury)
        finally:self.initial=prior

    def reference(self, dungeon):
        grade=GRADES[dungeon['grade_order']-1]
        state,power=party_for(self,grade,dungeon['recommended_power'])
        # The percentage wrapper preserves equipment/passive relationships while updating derived stats.
        squad=self.squad(state,seed=17)
        percent=round(100*dungeon['recommended_power']/max(1,power))
        scaled=self.plain(self.call('AsyncSnapshotLogic','ScaleCombatantsByPowerPercent',squad,percent))
        result=scaled['combatants']
        return result,{'growth_state':state,'unscaled_power':power,'power_percent':percent,
                       'actual_power':sum(m['power'] for m in result),'target_power':dungeon['recommended_power']}


DUEL_LUA=r'''
    -- Copied encounter specimens must have distinct entity identities within this new battle.
    for index,spec in ipairs(balanceRight) do spec.id='balance-right-'..tostring(index) end
    for index,spec in ipairs(balanceLeft) do spec.id='balance-left-'..tostring(index) end
    local encounter={kind='BOSS',themeId=balanceTheme,monsters=balanceRight}
    local state=_HeadlessCombatLogic:InitializeBattleState({},encounter,balanceSeed)
    assert(state~=nil and not state.invalid,'invalid monster duel')
    local leftUnits=_HeadlessCombatUnitTargetLogic:BuildUnits({},
        {kind='BOSS',themeId=balanceTheme,monsters=balanceLeft})
    assert(#leftUnits==1,'one left boss required')
    for _,unit in ipairs(leftUnits) do
        unit.id='balance-boss';unit.team='PARTY';unit.stableIndex=1
        table.insert(state.units,unit)
    end
    local seen={}
    for _,unit in ipairs(state.units) do
        assert(unit.id~=nil and seen[unit.id]~=true,'duplicate or missing comparison entity identity')
        seen[unit.id]=true
    end
    _PlacementCombatGridLogic:InitializeUnits(state.units,{})
    for _,unit in ipairs(leftUnits) do
        _PlacementCombatManaLogic:Initialize(unit)
        _MonsterSkillV2CombatLogic:Initialize(unit)
    end
    for _,unit in ipairs(state.units) do
        assert(unit.mp~=nil and unit.cooldownUntil~=nil,'comparison actor was not initialized: '..tostring(unit.id))
    end
    local outcome=_HeadlessCombatLogic:RunBattleTickLoop(state)
    local leftHp,rightHp,leftMax,rightMax,leftCasts=0,0,0,0,0
    for _,u in ipairs(state.units) do
        if u.team=='PARTY' then
            leftHp=leftHp+math.max(0,u.hp);leftMax=leftMax+u.maxHp
            for _,skill in ipairs(u.skills or {}) do
                if (u.cooldownUntil[skill.id] or 0)>0 then leftCasts=leftCasts+1 end
            end
        else rightHp=rightHp+math.max(0,u.hp);rightMax=rightMax+u.maxHp end
    end
    return {winner=outcome.winner,endTick=outcome.endTick,leftHp=leftHp,rightHp=rightHp,
            leftMaxHp=leftMax,rightMaxHp=rightMax,leftCasts=leftCasts,
            timedOut=leftHp>0 and rightHp>0,actorCount=#state.units}
'''


def monster_duel(host,left,right,theme,seed):
    g=host.lua.globals();g.balanceLeft=host.table(left);g.balanceRight=host.table(right)
    g.balanceTheme=theme;g.balanceSeed=seed
    result=host.plain(host.lua.execute(DUEL_LUA))
    host.errors[:]=[e for e in host.errors if 'CUE_BUDGET_EXHAUSTED' not in e]
    if host.errors:raise RuntimeError('Authored duel error: '+' | '.join(host.errors[-8:]))
    return result


def encounter(host,did,role,seed,factors):
    cache=host.__dict__.setdefault('_balance_encounters',{})
    key=(did,role,seed)
    if key not in cache:cache[key]=build_encounter(host,did,role,seed)
    e=copy.deepcopy(cache[key])
    for m in e['monsters']:
        f=factors.get(m['monsterId'],1.)
        for key in ['maxHp','hp','attack','magic']:
            if key in m:m[key]=max(1,round(m[key]*f))
    return e


def normal_measure(host,squad,did,factor,seeds):
    cleared=[]; hp_after_three=[]
    for seed in seeds:
        hp={m['characterId']:FULL_HP_BP for m in squad};wins=0
        for step in range(4):
            alive=[dict(m,currentHpBp=hp[m['characterId']]) for m in squad if hp[m['characterId']]>0]
            if not alive:break
            e=scale_monsters(encounter(host,did,'NORMAL',7919*seed+131*step+17,{}),factor)
            r=battle(host,alive,e,104729*seed+31*step+11)
            for cid,s in r['members'].items():hp[cid]=int(FULL_HP_BP*s['hp']/max(1,s['maxHp']))
            if r['winner']!='PARTY':break
            wins+=1
            if step==2:hp_after_three.append(sum(hp.values())/(len(squad)*FULL_HP_BP))
        cleared.append(wins)
    n=len(seeds)
    return {'p3':sum(x>=3 for x in cleared)/n,'p4':sum(x>=4 for x in cleared)/n,
            'mean_cleared':sum(cleared)/n,'cleared':cleared,
            'hp_after_three':sum(hp_after_three)/max(1,len(hp_after_three))}


def normal_factors(host,results):
    pool=host.rows('DungeonMonsterPoolData');by_id={}
    for r in pool:
        if r['monsterRole']=='NORMAL':by_id[r['monsterId']]=results[r['dungeonId']]['factor']
    for r in pool:
        if r['monsterRole']=='ELITE' and r['monsterId'] not in by_id:
            by_id[r['monsterId']]=results[r['dungeonId']]['factor']
    return by_id


def group_measure(host,did,factor,factors,seeds,attack_factor=None):
    wins=0;remaining=[]
    for seed in seeds:
        normal=encounter(host,did,'NORMAL',seed,factors)['monsters']
        elite=encounter(host,did,'ELITE',seed+13,factors)['monsters']
        # Three copies of each authored NORMAL candidate, rather than duplicating one random draw.
        pool=[r for r in host.rows('DungeonMonsterPoolData') if r['dungeonId']==did and r['monsterRole']=='NORMAL']
        by_id={m['monsterId']:m for m in normal}
        for row in pool:
            if row['monsterId'] not in by_id:
                # Build the actual encounter with this candidate by finding one deterministic seed.
                for probe in range(1,200):
                    found=encounter(host,did,'NORMAL',probe,factors)['monsters']
                    if any(x['monsterId']==row['monsterId'] for x in found):
                        by_id[row['monsterId']]=next(x for x in found if x['monsterId']==row['monsterId']);break
                else:raise ValueError('NORMAL candidate was never selected')
        right=[copy.deepcopy(by_id[r['monsterId']]) for r in pool for _ in range(3)]+[copy.deepcopy(elite[0])]
        boss=scale_monsters(encounter(host,did,'BOSS',seed,{}),factor,attack_factor)['monsters']
        r=monster_duel(host,boss,right,host.dungeon_rows[did]['theme'],104729*seed+17)
        wins+=r['winner']=='PARTY';remaining.append(r['leftHp']/max(1,r['leftMaxHp']))
    return {'win':wins/len(seeds),'hp_left':sum(remaining)/len(seeds),'opponents':7}


def tier_measure(host,did,role,factor,boss_factor,seeds,boss_attack_factor=None):
    wins=0;remaining=[];margins=[];timeouts=0;ratio=1.5 if role=='HIDDEN_BOSS' else 2.
    for seed in seeds:
        left=scale_monsters(encounter(host,did,role,seed,{}),factor)['monsters']
        right=scale_monsters(encounter(host,did,'BOSS',seed,{}),boss_factor*ratio,
            (boss_attack_factor if boss_attack_factor is not None else boss_factor)*ratio)['monsters']
        r=monster_duel(host,left,right,host.dungeon_rows[did]['theme'],104729*seed+31)
        wins+=r['winner']=='PARTY';remaining.append(r['leftHp']/max(1,r['leftMaxHp']))
        # The PvE timeout awards the defender. Relative strength uses remaining-HP fractions
        # when both live; counting that rule as a duel win would bias every tier toward the right.
        margins.append(r['leftHp']/max(1,r['leftMaxHp'])-r['rightHp']/max(1,r['rightMaxHp']))
        timeouts+=r['timedOut']
    return {'win':wins/len(seeds),'hp_left':sum(remaining)/len(seeds),
            'health_margin':sum(margins)/len(seeds),'timeout_rate':timeouts/len(seeds),
            'normal_boss_reference_scale':ratio}


_WORKER={}
def init_worker(root,reference,work):
    initial=json.loads(Path(reference).read_text(encoding='utf-8'))['initial_state']
    _WORKER.update(host=AttritionHost(Path(root),initial),work=Path(work))


def task(stage,did,ntrain,nvalidate,validate_only,refine=False,validation_start=101):
    h=_WORKER['host'];work=_WORKER['work'];start=time.monotonic()
    train=list(range(1,ntrain+1)); validation=list(range(validation_start,validation_start+nvalidate))
    d=h.dungeon_rows[did];squad,reference=h.reference(d)
    if stage=='normal':measure=lambda factor,seeds:normal_measure(h,squad,did,factor,seeds)
    elif stage=='boss':
        normals=json.loads((work/'normal.json').read_text(encoding='utf-8'))['dungeons']
        factors=normal_factors(h,normals) if not validate_only else {}
        measure=lambda factor,seeds:group_measure(h,did,factor,factors,seeds)
    else:
        bosses=json.loads((work/'boss.json').read_text(encoding='utf-8'))['dungeons']
        boss_factor=bosses[did]['factor'] if not validate_only else 1.
        role='HIDDEN_BOSS' if stage=='hidden' else 'DIMENSIONAL_BOSS'
        boss_attack=bosses[did].get('attack_factor',boss_factor) if not validate_only else 1.
        measure=lambda factor,seeds:tier_measure(h,did,role,factor,boss_factor,seeds,boss_attack)
    if validate_only:factor=1.;training=None
    elif refine and stage=='normal':
        prior=json.loads((work/'normal.json').read_text(encoding='utf-8'))['dungeons'][did]['factor']
        train=list(range(1,17))+list(range(101,125))
        candidates=[(prior*m,measure(prior*m,train)) for m in [.96,.98,1.,1.02,1.04,1.06,1.08]]
        factor,training=min(candidates,key=lambda fr:(max(0,.8-fr[1]['p3'])+max(0,fr[1]['p4']-.2),
            1-fr[1]['p3']+fr[1]['p4'],abs(fr[1]['mean_cleared']-3)))
    else:
        lo,hi=.025,40.;attempts=[]
        for _ in range(11):
            factor=math.sqrt(lo*hi);r=measure(factor,train);attempts.append((factor,r))
            if stage=='normal':
                # Choose the boundary between clearing three and four; neither two nor four is the target.
                strong=r['mean_cleared']<3.
            elif stage=='boss':strong=r['win']>=.9
            else:strong=r['health_margin']>=0
            if strong:hi=factor
            else:lo=factor
        if stage=='normal':
            factor,training=min(attempts,key=lambda fr:(max(0,.8-fr[1]['p3'])+max(0,fr[1]['p4']-.2),
                abs(fr[1]['mean_cleared']-3),abs(math.log(fr[0]))))
        elif stage=='boss':
            factor,training=min(attempts,key=lambda fr:(max(0,.9-fr[1]['win']),fr[0]))
            factor*=1.05
        else:factor,training=min(attempts,key=lambda fr:abs(fr[1]['health_margin']))
    measured=measure(factor,validation)
    h.verify()
    return {'dungeon_id':did,'factor':factor,'reference':reference,'training':training,
            'definition_signature':definition_signature(h.root,did,stage),
            'training_seed_ranges':[] if validate_only else ([[1,16],[101,124]] if refine else [[1,ntrain]]),
            'validation_seed_range':[validation_start,validation_start+nvalidate-1],
            'validation':measured,'elapsed_seconds':round(time.monotonic()-start,2)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.splitlines()[0]);p.add_argument('--root',default='.')
    p.add_argument('--reference-account',required=True);p.add_argument('--work',required=True)
    p.add_argument('--stage',choices=['normal','boss','hidden','dimensional'],required=True)
    p.add_argument('--workers',type=int,default=6);p.add_argument('--train-seeds',type=int,default=8)
    p.add_argument('--validate-seeds',type=int,default=24);p.add_argument('--dungeons',default='')
    p.add_argument('--validate-only',action='store_true');p.add_argument('--refine',action='store_true')
    p.add_argument('--merge-verified',action='store_true')
    p.add_argument('--validation-start',type=int,default=101);a=p.parse_args(argv)
    work=Path(a.work);work.mkdir(parents=True,exist_ok=True)
    from .dungeon_combat_bench import DungeonBenchHost
    host=DungeonBenchHost(Path(a.root));ids=[d['dungeon_id'] for d in host.dungeons()]
    if a.dungeons:ids=[d for d in ids if d in a.dungeons.split(',')]
    prior=work/(a.stage+('.verified' if a.merge_verified else '')+'.json')
    results=json.loads(prior.read_text(encoding='utf-8'))['dungeons'] if a.refine or a.merge_verified else {}
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,
            initargs=(str(Path(a.root).resolve()),a.reference_account,str(work))) as pool:
        futures={pool.submit(task,a.stage,d,a.train_seeds,a.validate_seeds,a.validate_only,a.refine,a.validation_start):d for d in ids}
        for f in as_completed(futures):
            r=f.result();results[r['dungeon_id']]=r;print(json.dumps(r,ensure_ascii=False),flush=True)
            (work/(a.stage+('.verified' if a.validate_only else '')+'.json')).write_text(json.dumps(
                {'stage':a.stage,'seed_ranges':{'train':None if a.validate_only else [1,a.train_seeds],'validation':None if a.merge_verified else [a.validation_start,a.validation_start+a.validate_seeds-1]},
                 'dungeons':results},ensure_ascii=False,indent=2),encoding='utf-8')
    return 0

if __name__=='__main__':raise SystemExit(main())
