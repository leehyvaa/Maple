"""Offline, inspectable reports for standalone/held-out synergy valuation."""
import json
from collections import Counter
from html import escape

GRADES={'COMMON':'일반','RARE':'희귀','EPIC':'영웅','LEGENDARY':'전설','ULTIMATE':'궁극'}
KINDS={'stat':'스탯','weapon':'무기 장착','weapon_step':'무기 단계 증가','skill':'슬롯 스킬',
       'unique':'고유 스킬 교체','unique_step':'고유 단계 증가','count_total':'스킬 개수 누적','count_step':'스킬 개수 증가'}
STATS={'str':'힘','agi':'민첩','int':'지능','vit':'체력','sense':'감각','luck':'행운'}


def number(v):return '보류' if v is None else f'{v:+.2f}'


def dimension(kind,key):
    if kind=='stat':
        stat,step=key.split(':');return f'{STATS[stat]} (+{step} 실험 / 1점 환산)'
    if key in GRADES:return GRADES[key]
    return ('레벨 ' if kind.startswith('weapon') else '개수 ')+key


def korean_report(r):
    counts=Counter(x['status'] for x in r['outliers'])
    lines=['# 단독 70% · 검증 시너지 30% 전투력 분석','',
        '**게임 표시 전투력·장비·스킬 수치는 변경하지 않았다. 다음 값은 새 평가 방식으로 측정한 배분 검토 자료다.**','',
        f"{r['battle_count']:,}전, {r['context_count']}개 조건, 계획 구성 {r['candidate_build_count']:,}개. 무기 {r['catalog_counts']['weapons']}종·슬롯 스킬 {r['catalog_counts']['skills']}종·고유 {r['catalog_counts']['unique_stages']}단계.",
        f"짝비교 산정 {r['identified_rows']:,}/{r['planned_rows']:,}, 고점 상승이 95% 구간에서 재현된 조건행 {r['high_reproduced_rows']:,}개.",
        f"실행 ID `{r['run_id']}`, 입력 ID `{r['source_id']}`.",'',
        '[대시보드](index.html) · [평균 데이터](averages.csv) · [항목별 데이터](items.csv) · [고점 조합과 조건별 결과](contexts.csv) · [이상치 목록](outliers.csv)','',
        '## 평가식','',
        '`단독 S = 최소 기준에 대상을 추가한 기여`',
        '`고점 H = 탐색 시드로 선택한 시너지 조합에서, 별도 검증 시드로 측정한 대상 추가 기여`',
        '`배분 후보 C = 0.7 × S + 0.3 × H`',
        '`시너지 상승분 = H − S`','',
        '시너지 상대 비교에서도 대상을 제외한 장비·스킬·슬롯·상대·난수는 같게 유지한다. 조합 전체 성능을 해당 항목에 귀속하지 않는다.',
        '고점 재현은 검증에서 H−S의 95% 구간 하한이 0보다 클 때만 인정한다. 재현에 실패해도 다른 후보로 바꿔 고르거나 음수를 0으로 덮지 않는다. 그 합산값은 **잠정**이다.',
        '탐색 후보에는 단독 기준도 포함한다. 시너지 후보가 이를 넘지 못하면 단독 기준을 선택해 H=S로 두며 시너지 검출로 세지 않는다.',
        '표의 `검토 가능`은 가중 평균 산정이 안정적이고 고점 재현 또는 탐색에서 단독 기준이 선택된 조건행이 80% 이상인 경우다. 실제 게임 적용 승인이나 최적 밸런스 확정은 아니다.','',
        '## 항목별 평균','']
    for kind,label in KINDS.items():
        lines.extend([f'### {label}','',
            '| 구분 | 모드 | 현재 표시 증가 | 단독 S | 검증 고점 H | 70:30 C | 산정률 | 고점 재현률 | 판단 |',
            '|---|---|---:|---:|---:|---:|---:|---:|---|'])
        rows=[x for x in r['summary'] if x['kind']==kind]
        order=lambda x: (list(GRADES).index(x['dimension']) if x['dimension'] in GRADES else (int(x['dimension']) if x['dimension'].isdigit() else list(STATS).index(x['dimension'].split(':')[0])*10+int(x['dimension'].split(':')[1])),x['mode'])
        for x in sorted(rows,key=order):
            w=x['weighted'];status='검토 가능' if x['allocation_status']=='REVIEWABLE' else '잠정'
            lines.append(f"| {dimension(kind,x['dimension'])} | {x['mode']} | {number(w['current_points'])} | {number(x['solo']['mean_points'])} | {number(x['high']['mean_points'])} | {number(w['mean_points'])} | {w['coverage']:.1%} | {x['high_reproduced_fraction']:.1%} | {status} |")
        if kind=='weapon':lines.extend(['','무기 없음 대비 기여. 같은 레벨의 검·지팡이 평균이며, 산정률이 낮으면 절대 점수 개편값으로 쓰지 않는다.',''])
        if kind=='unique':lines.extend(['','고유 스킬은 필수이므로 10계열 1단계 평균과 비교한 교체 기여다. 절대 고유 스킬 점수를 뜻하지 않는다.',''])
    lines.extend(['## 같은 등급 내 이상치','',
        f"두 모드 동일 방향 반복 {counts['CROSS_MODE_REPEATED']}개, 모드 의존 {counts['CONTEXT_DEPENDENT']}개. 비검출은 균형 인증이 아니다.",
        '격차는 대상의 70:30 점수에서 동일 조건·등급의 다른 항목 평균을 뺀 값. ★는 해당 모드가 배경 수·산정률·신뢰구간·방향 일치·격차 크기 기준을 충족함을 뜻한다.',
        '무기 레벨별 두 항목의 격차는 어느 쪽이 목표값인지 결정하지 못한다. 고점 재현 경고가 있는 후보는 단독·조합 성능을 먼저 재검증한다.','',
        '| 종류 | 등급 | 항목 / ID | 1v1 격차 | 3v3 격차 | 판정 | 고점 재현 경고 |',
        '|---|---|---|---:|---:|---|---|'])
    flagged=[x for x in r['outliers'] if x['status']!='NOT_REPEATED']
    for x in sorted(flagged,key=lambda x:(x['status']!='CROSS_MODE_REPEATED',x['kind'],x['grade'],x['key'])):
        modes={m['mode']:m for m in x['modes']}
        def val(mode):
            m=modes.get(mode);return '미실행' if m is None else number(m['mean_points'])+(' ★' if m['repeated'] else '')
        label='양 모드 반복' if x['status']=='CROSS_MODE_REPEATED' else '모드 의존'
        lines.append(f"| {KINDS[x['kind']]} | {GRADES.get(x['grade'],x['grade'])} | {x['label']} / `{x['key']}` | {val('1v1')} | {val('3v3')} | {label} | {'있음' if x['high_reproduction_warning'] else '없음'} |")
    lines.extend(['','## 범위와 한계',''])
    lines.extend('- '+x for x in r['limitations'])
    return '\n'.join(lines)+'\n'


def render(r):
    raw=json.dumps(r,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    return '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>단독·시너지 전투력 연구</title><style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#10191d;color:#e7f1ef}body{margin:0;padding:28px;max-width:1500px;margin:auto}h1{font-size:28px;margin:8px 0}p{line-height:1.7;color:#b8ccc7}a{color:#8ee1bd}.card{background:#1b292d;padding:20px;border:1px solid #354c4a;border-radius:14px;margin:18px 0}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}th,td{text-align:right;padding:11px;border-bottom:1px solid #344644}th:first-child,td:first-child{text-align:left}th{color:#9de2c8}select,input{background:#10191d;color:inherit;border:1px solid #66847b;border-radius:6px;padding:10px;margin:4px}label{display:inline-block}.warn{color:#ffcd88}.good{color:#8ce3b5}details{margin:15px 0}summary{cursor:pointer;padding:8px}small{color:#a6beb7}.links{display:flex;flex-wrap:wrap;gap:16px}@media(max-width:600px){body{padding:14px}h1{font-size:23px}.card{padding:12px}input{max-width:85%}}</style>
<small>전투력 배분 검토 / 70 : 30</small><h1>단독 성능과 시너지 고점을 따로 평가</h1>
<p id="scope"></p><div class="card"><strong>단독 기여 × 70% + 별도 난수로 검증한 고점 기여 × 30%</strong><p>게임 점수와 밸런스 데이터는 자동 변경되지 않습니다. 고점 상승이 재현되지 않은 값은 잠정치입니다. 개별 배분 점수를 그대로 합쳐 파티 총점으로 사용하지 마세요.</p><div class="links"><a href="REPORT_KO.md">한글 보고서</a><a href="averages.csv" download>평균 CSV</a><a href="items.csv" download>항목 CSV</a><a href="contexts.csv" download>고점 조합 CSV</a><a href="outliers.csv" download>이상치 CSV</a></div></div>
<label>분석 <select id="kind"></select></label><label>모드 <select id="mode"><option>1v1</option><option>3v3</option></select></label><label>항목 검색 <input id="search" placeholder="이름 또는 ID"></label>
<div class="card"><h2>등급·스탯별 평균</h2><div class="scroll"><table><thead><tr><th>구분</th><th>현재 표시</th><th>단독 S</th><th>검증 고점 H</th><th>70:30 C</th><th>산정률</th><th>고점 재현률</th><th>상태</th></tr></thead><tbody id="averages"></tbody></table></div></div>
<div class="card"><h2>개별 항목</h2><p>행 아래 상세에서 고점을 만든 장착 조합과 단독·시너지 차이를 확인할 수 있습니다.</p><div class="scroll"><table><thead><tr><th>항목</th><th>등급</th><th>단독</th><th>고점</th><th>70:30</th><th>고점 재현률</th><th>상태</th></tr></thead><tbody id="items"></tbody></table></div><div id="details"></div></div>
<div class="card"><h2>동일 등급 이상치</h2><p>현재 선택한 모드에서 반복 기준을 충족한 항목입니다. +는 같은 등급 대비 강세, −는 약세입니다.</p><div class="scroll"><table><thead><tr><th>항목</th><th>등급</th><th>평균 격차</th><th>95% 구간</th><th>판정</th><th>고점 재현</th></tr></thead><tbody id="outliers"></tbody></table></div></div>
<details class="card"><summary>평가 범위와 한계</summary><ul id="limits"></ul></details>
<script type="application/json" id="data">'''+raw+'''</script><script>
const r=JSON.parse(document.getElementById('data').textContent), kinds='''+json.dumps(KINDS,ensure_ascii=False)+''', grades='''+json.dumps(GRADES,ensure_ascii=False)+''', stats='''+json.dumps(STATS,ensure_ascii=False)+''';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])), num=n=>n==null?'보류':(n>=0?'+':'')+n.toFixed(2), pct=n=>(100*n).toFixed(1)+'%', status=x=>x.allocation_status==='REVIEWABLE'?'<span class="good">검토 가능</span>':'<span class="warn">잠정</span>';
$('scope').textContent=r.battle_count.toLocaleString()+'전 · '+r.context_count+'개 조건 · 단독/고점 짝비교 산정 '+r.identified_rows+'/'+r.planned_rows+' · 실제 게임 수치 변경 없음';
$('kind').innerHTML=Object.entries(kinds).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');
$('limits').innerHTML=r.limitations.map(x=>'<li>'+esc(x)+'</li>').join('');
const label=(k,d)=>k==='stat'?(stats[d.split(':')[0]]+' +'+d.split(':')[1]+' 실험 / 1점 환산'):(grades[d]||d);
function update(){const kind=$('kind').value,mode=$('mode').value,q=$('search').value.toLowerCase(),match=x=>(x.label+' '+x.key).toLowerCase().includes(q);
$('averages').innerHTML=r.summary.filter(x=>x.kind===kind&&x.mode===mode).map(x=>'<tr><td>'+esc(label(kind,x.dimension))+'</td><td>'+num(x.weighted.current_points)+'</td><td>'+num(x.solo.mean_points)+'</td><td>'+num(x.high.mean_points)+'</td><td>'+num(x.weighted.mean_points)+'</td><td>'+pct(x.weighted.coverage)+'</td><td>'+pct(x.high_reproduced_fraction)+'</td><td>'+status(x)+'</td></tr>').join('');
const items=r.items.filter(x=>x.kind===kind&&x.mode===mode&&match(x));
$('items').innerHTML=items.map(x=>'<tr><td>'+esc(x.label)+'<br><small>'+esc(x.key)+'</small></td><td>'+esc(grades[x.grade]||x.grade)+'</td><td>'+num(x.solo.mean_points)+'</td><td>'+num(x.high.mean_points)+'</td><td>'+num(x.weighted.mean_points)+'</td><td>'+pct(x.high_reproduced_fraction)+'</td><td>'+status(x)+'</td></tr>').join('');
$('details').innerHTML=items.map(x=>'<details><summary>'+esc(x.label)+' — 고점 조합·측정 상세</summary><div class="scroll"><table><tr><th>조건</th><th>단독</th><th>고점</th><th>상승분</th><th>고점 재현</th><th>선택된 조합</th></tr>'+r.context_rows.filter(v=>v.kind===kind&&v.key===x.key&&v.mode===mode).map(v=>'<tr><td>'+esc(v.context_id)+'</td><td>'+num(v.solo_points)+'</td><td>'+num(v.high_points)+'</td><td>'+num(v.synergy_delta)+'</td><td>'+(v.high_reproduced?'재현':'보류')+'</td><td>'+esc(JSON.stringify(v.selected_support))+'</td></tr>').join('')+'</table></div></details>').join('');
$('outliers').innerHTML=r.outliers.filter(x=>x.kind===kind&&match(x)).flatMap(x=>x.modes.filter(m=>m.mode===mode&&m.repeated).map(m=>'<tr><td>'+esc(x.label)+'<br><small>'+esc(x.key)+'</small></td><td>'+esc(grades[x.grade]||x.grade)+'</td><td>'+num(m.mean_points)+'</td><td>'+m.ci95.map(num).join(' ~ ')+'</td><td>'+(x.status==='CROSS_MODE_REPEATED'?'양 모드 반복':'모드 의존')+'</td><td>'+pct(m.high_reproduced_fraction)+'</td></tr>')).join('');}
for(const id of ['kind','mode','search'])$(id).addEventListener('input',update);update();</script></html>'''
