"""Create the current, reusable monster-balance report from post-publication checks."""
from __future__ import annotations
import argparse
import csv
import hashlib
import html
import io
import json
from pathlib import Path
from .monster_attrition_balance import definition_signature


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',default='.')
    parser.add_argument('--work',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args(argv);root=Path(args.root).resolve();work=Path(args.work);out=Path(args.out)
    stages={stage:json.loads((work/(stage+'.verified.json')).read_text(encoding='utf-8'))
            for stage in ['normal','boss','hidden','dimensional']}
    if any(len(stage['dungeons'])!=20 for stage in stages.values()):raise ValueError('Incomplete verification')
    old_monsters=work/'before_final_boss_MonsterFullData.csv'
    old_rules=work/'before_final_boss_CombatRuntimeRuleData.csv'
    preserved_monsters=list(csv.DictReader(old_monsters.open(encoding='utf-8-sig',newline=''))) if old_monsters.exists() else None
    preserved_rules=list(csv.DictReader(old_rules.open(encoding='utf-8-sig',newline=''))) if old_rules.exists() else None
    for name,stage in stages.items():
        stage['seed_ranges']['train']=None
        for did,result in stage['dungeons'].items():
            if result['training'] is not None:raise ValueError('Report requires validation-only results')
            result['training_seed_ranges']=[]
            if 'definition_signature' not in result:
                if preserved_monsters is None or preserved_rules is None:raise ValueError('Legacy results require preserved input tables or revalidation')
                result['definition_signature']=definition_signature(root,did,name,monster_rows=preserved_monsters,rule_rows=preserved_rules)
                result['definition_signature_provenance']='Reconstructed from preserved inputs before final boss refinement; unchanged relevant rows verified'
            if result['definition_signature']!=definition_signature(root,did,name):
                raise ValueError('Validation inputs drifted: '+name+'/'+did)
    rows=[]
    for did,normal in sorted(stages['normal']['dungeons'].items()):
        rows.append({'dungeon_id':did,'recommended_power':normal['reference']['target_power'],
            'fixture_power':normal['reference']['actual_power'],'normal_p3':normal['validation']['p3'],
            'normal_p4':normal['validation']['p4'],'normal_mean_cleared':normal['validation']['mean_cleared'],
            'boss_vs_6_normal_1_elite_win':stages['boss']['dungeons'][did]['validation']['win'],
            'hidden_vs_boss_1_5_health_margin':stages['hidden']['dungeons'][did]['validation']['health_margin'],
            'dimensional_vs_boss_2_health_margin':stages['dimensional']['dungeons'][did]['validation']['health_margin']})
    summary={'normal_p3':sum(r['normal_p3'] for r in rows)/20,'normal_p4':sum(r['normal_p4'] for r in rows)/20,
             'normal_mean_cleared':sum(r['normal_mean_cleared'] for r in rows)/20,
             'boss_win':sum(r['boss_vs_6_normal_1_elite_win'] for r in rows)/20,
             'boss_min_win':min(r['boss_vs_6_normal_1_elite_win'] for r in rows),
             'hidden_max_abs_health_margin':max(abs(r['hidden_vs_boss_1_5_health_margin']) for r in rows),
             'dimensional_max_abs_health_margin':max(abs(r['dimensional_vs_boss_2_health_margin']) for r in rows)}
    if summary['boss_min_win']<.9:raise ValueError('A boss remains below the 90% calibration target; refine and revalidate it first')
    catalogs=root/'RootDesk/MyDesk/Data/Catalogs'
    previous_species=work/'before_species_MonsterFullData.csv'
    tier_inputs_unchanged=None
    if previous_species.exists():
        old={r['monsterId']:r for r in csv.DictReader(previous_species.open(encoding='utf-8-sig',newline=''))}
        current={r['monsterId']:r for r in csv.DictReader((catalogs/'MonsterFullData.csv').open(encoding='utf-8-sig',newline=''))}
        protected=set()
        for name in ['DungeonHiddenBossPoolData','DungeonDimensionalBossPoolData','DungeonMonsterPoolData']:
            for row in csv.DictReader((catalogs/(name+'.csv')).open(encoding='utf-8-sig',newline='')):
                if name!='DungeonMonsterPoolData' or row['monsterRole']=='BOSS':protected.add(row['monsterId'])
        tier_inputs_unchanged=all(old[mid]==current[mid] for mid in protected)
        if not tier_inputs_unchanged:
            changed={mid for mid in protected if old[mid]!=current[mid]}
            affected=set()
            for name in ['DungeonHiddenBossPoolData','DungeonDimensionalBossPoolData','DungeonMonsterPoolData']:
                for row in csv.DictReader((catalogs/(name+'.csv')).open(encoding='utf-8-sig',newline='')):
                    if row['monsterId'] in changed and (name!='DungeonMonsterPoolData' or row['monsterRole']=='BOSS'):
                        affected.add(row['dungeonId'])
            for did in affected:
                for stage in ['hidden','dimensional']:
                    if stages[stage]['dungeons'][did].get('definition_signature')!=definition_signature(root,did,stage):
                        raise ValueError('Changed tier comparison inputs must be revalidated: '+did+'/'+stage)
    before={r['monsterId']:r for r in csv.DictReader((work/'before_MonsterFullData.csv').open(encoding='utf-8-sig',newline=''))}
    changes=[]
    for row in csv.DictReader((catalogs/'MonsterFullData.csv').open(encoding='utf-8-sig',newline='')):
        for field in ['hp','attack']:
            old=before[row['monsterId']][field]
            if row[field]!=old:changes.append({'monster_id':row['monsterId'],'name':row['displayName'],
                                             'field':field,'before':int(old),'after':int(row[field])})
    sources=[catalogs/'MonsterFullData.csv',catalogs/'CombatRuntimeRuleData.csv',root/'master/monsters.json']
    source_hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    report={'status':'completed','protocol':'production mLua 50ms battle ticks; no inter-node healing; HP carry',
            'scope':'20 dungeons, representative authored three-character squad normalized to existing recommended power',
            'limits':['Representative build probabilities; not a guarantee for every player build.',
                      'No between-node recovery, food, injury, ambush, event or live-run boss empowerment.',
                      'Monster duels use detached teams and authored skills; they do not reproduce live shared-boss participation.',
                      'Tier comparisons time out with both alive; relative strength uses normalized remaining HP difference, not PvE timeout wins.'],
            'summary':summary,'source_hashes':source_hashes,'verification':stages,'stat_changes':changes,
            'tier_monster_inputs_unchanged_after_species_refinement':tier_inputs_unchanged}
    evidence=work/'final_verification.json'
    if evidence.exists():report['implementation_verification']=json.loads(evidence.read_text(encoding='utf-8'))
    out.mkdir(parents=True,exist_ok=True)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for name,data in [('dungeons.csv',rows),('monster_stat_changes.csv',changes)]:
        stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(data);(out/name).write_text(stream.getvalue(),encoding='utf-8-sig')
    pct=lambda value:f'{value*100:.1f}%'
    text=f'''# 현행 몬스터 전투 밸런스

20개 던전에 실제 반영한 스펙을 기존 전투 시뮬레이터의 생산 mLua로 검증했습니다.
대표 3인 소대는 던전 권장 전투력에 맞춰 구성하며, 노드 사이 회복 없이 HP를 이어갑니다.

- 일반 노드 3연승: {pct(summary['normal_p3'])}; 4연승: {pct(summary['normal_p4'])}; 평균 {summary['normal_mean_cleared']:.2f}연승.
- 일반 보스 대 일반 6마리·약화 정예 1마리: 평균 승률 {pct(summary['boss_win'])}, 최저 {pct(summary['boss_min_win'])}.
- 히든·차원: 일반 보스 HP·공격·마법을 각각 1.5배·2배로 강화한 비교 개체와 남은 HP 비율 차이 최대 {summary['hidden_max_abs_health_margin']*100:.1f}%p·{summary['dimensional_max_abs_health_margin']*100:.1f}%p.
- 정예: 2마리, 다음 등급 NORMAL과 같은 스펙, 최종 주는 피해 ×0.5·받는 피해 ×1.5.

[던전별 결과](dungeons.csv) · [개체별 HP·공격 변경](monster_stat_changes.csv) · [시드·기준 소대·전체 검증 JSON](report.json)

종류별 보정 이후 다시 측정한 실제 데이터 결과입니다. 시드 범위·표본 수는 report.json의 각 던전 validation_seed_range를 따릅니다.
일반 종류별 보정에서 바뀌지 않은 티어 비교 입력은 기존 검증을 유지합니다. 이후 보스 정의를 추가 조정한 던전은 히든·차원도 다시 측정하며, 보고서 생성 시 해당 입력 서명을 대조합니다.
몬스터 대 몬스터 비교에서 양쪽 생존 시 제한 시간의 PvE 판정은 오른쪽 승리이므로, 티어 강도에는 승률을 사용하지 않습니다.
기준 소대의 확률적 결과이며 모든 장비·스킬 조합의 승패를 보장하지 않습니다. 회복·부상·기습·이벤트·실시간 공유 보스 난입은 이 실험 범위 밖입니다.
'''
    (out/'README.md').write_text(text,encoding='utf-8')
    cells=''.join('<tr><td>'+html.escape(r['dungeon_id'])+'</td><td>'+str(r['recommended_power'])+'</td>'+
        ''.join('<td>'+pct(r[k])+'</td>' for k in ['normal_p3','normal_p4','boss_vs_6_normal_1_elite_win'])+
        ''.join(f'<td>{r[k]*100:+.1f}%p</td>' for k in ['hidden_vs_boss_1_5_health_margin','dimensional_vs_boss_2_health_margin'])+'</tr>' for r in rows)
    (out/'index.html').write_text(f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>몬스터 전투 밸런스</title>
<style>body{{font-family:system-ui,sans-serif;background:#edf4f8;color:#18324b;max-width:1100px;margin:32px auto;padding:16px}}table{{border-collapse:collapse;background:white;width:100%}}th,td{{padding:10px;border-bottom:1px solid #d4e0e9;text-align:right}}td:first-child,th:first-child{{text-align:left}}a{{color:#13569e}}.wrap{{overflow:auto}}</style>
<h1>몬스터 전투 밸런스</h1><p>실제 반영된 20개 던전 · 회복 없는 HP 이어가기 · 대표 3인 소대</p>
<p>3연승 {pct(summary['normal_p3'])} / 4연승 {pct(summary['normal_p4'])} · 보스 1 대 일반 6+정예 1 평균 승률 {pct(summary['boss_win'])}</p>
<p>히든·차원은 스킬을 유지한 채 각각 1.5배·2배 일반 보스와 남은 HP 비율을 비교했습니다. 모든 플레이어 구성의 승패를 보장하는 수치는 아닙니다.</p>
<div class="wrap"><table><thead><tr><th>던전</th><th>권장 전투력</th><th>3연승</th><th>4연승</th><th>보스 승률</th><th>히든 HP 차이</th><th>차원 HP 차이</th></tr></thead><tbody>{cells}</tbody></table></div>
<p><a href="dungeons.csv">던전 CSV</a> · <a href="monster_stat_changes.csv">스펙 변경 CSV</a> · <a href="report.json">검증 JSON</a> · <a href="README.md">범위와 한계</a> · <a href="../index.html">연구실</a></p></html>''',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False));return 0


if __name__=='__main__':raise SystemExit(main())
