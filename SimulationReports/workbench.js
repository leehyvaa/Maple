'use strict';
(() => {
  const $ = id => document.getElementById(id), M = BalanceModel;
  if (!window.BALANCE_DATA) { $('status').textContent = '입력 자료를 불러오지 못했습니다. 이 폴더의 새로고침.cmd를 실행하세요.'; return; }
  const base = BALANCE_DATA.tables;
  let tables = M.clone(base), current, draft;
  const a = {days:90,runs:6,score:80,safe:80,emergency:10,kills:12,elites:1,mines:3,bossRate:20,
    manaRank:1,materialRank:2,bossTier:'Standard',midDay:15,highDay:40,topDay:70,baseMeso:500,mana:8,material:.5};
  const fmt = v => Math.round(v).toLocaleString('ko-KR');
  const gradeNames = {LOW:'하급',MID:'중급',HIGH:'상급',TOP:'최상급'};
  function numeric(label, value, set, min=0, max=100000000, step=1) {
    const input=document.createElement('input'); input.type='number'; input.value=value;
    input.min=min; input.max=max; input.step=step; input.setAttribute('aria-label',label);
    input.addEventListener('change',()=>{
      const v=Number(input.value);
      if (!Number.isFinite(v) || v<min || v>max || Math.abs(v/step-Math.round(v/step))>1e-6 || input.value==='') {
        input.value=value; $('status').textContent=`${label}: ${min}~${max} 범위로 입력하세요.`; return;
      }
      const previous=value;
      if(set(v)===false) { input.value=previous; return; }
      value=v; refresh();
    }); return input;
  }
  function field(parent,label,input) { const d=document.createElement('label');d.className='field';const s=document.createElement('span');s.textContent=label;d.append(s,input);parent.append(d); }
  function assumption(parent,key,label,min,max,step=1) { field($(parent),label,numeric(label,a[key],v=>{
    if ((key==='safe' && v+a.emergency>100)||(key==='emergency'&&v+a.safe>100)) { $('status').textContent='정상 탈출과 비상 탈출의 합은 100% 이하여야 합니다.';return false; }
    const next={...a,[key]:v};
    if(next.midDay>next.highDay || next.highDay>next.topDay) { $('status').textContent='등급 진입일은 중급 → 상급 → 최상급 순서여야 합니다.'; return false; }
    a[key]=v;
  },min,max,step)); }
  function editor(parent,table,row,column,label,divisor=1,min=0,max=100000000) {
    const input=numeric(label,Number(row[column])/divisor,v=>{
      if(column==='miningExpMin'&&v>Number(row.miningExpMax) || column==='miningExpMax'&&v<Number(row.miningExpMin)) {
        $('status').textContent='채광 최소 경험치는 최대 경험치보다 클 수 없습니다.';return false;
      }
      row[column]=String(Math.round(v*divisor));
    },min,max,divisor===1?1:.01);
    parent.append(input); return input;
  }
  function renderEditors() {
    for(const id of ['gradeEditor','monsterEditor','levelEditor','progressionEditor','costEditor','mesoEditor']) $(id).replaceChildren();
    for(const row of tables.SettlementProgressionGradeData) {
      const tr=document.createElement('tr'), name=document.createElement('td');name.textContent=gradeNames[row.grade];tr.append(name);
      for(const col of ['miningExpMin','miningExpMax','miningExpMaxBonusBp','bossExpStandard','bossExpEmpowered','bossExpHidden','bossExpDimensional']) {
        const td=document.createElement('td');editor(td,'SettlementProgressionGradeData',row,col,name.textContent+' '+col,col==='miningExpMaxBonusBp'?100:1,0,col==='miningExpMaxBonusBp'?20:100000000);tr.append(td);
      } $('gradeEditor').append(tr);
    }
    renderMonsters();
    for(const row of tables.LevelGrowthData.filter(r=>Number(r.level)<10)) {
      const holder=document.createElement('span');const input=editor(holder,'LevelGrowthData',row,'requiredExp',`${row.level}레벨 필요 경험치`,1,1);
      field($('levelEditor'),`${row.level} → ${Number(row.level)+1}레벨`,input);
    }
    for(const [id,label,min] of [['EXPEDITION_LEVEL_XP_BASE','원정대 필요량 기본값',0],['EXPEDITION_LEVEL_XP_STEP','원정대 필요량 계수 × 현재 레벨',1],
      ['EXPEDITION_LEVEL_SOFT_CAP','원정대 필요량 배율 시작 레벨',0],['EXPEDITION_LEVEL_POST_CAP_MULTIPLIER_BP','시작 레벨 이후 필요량 배율 (bp)',0],
      ['EXPEDITION_SETTLEMENT_XP','탐험 정산당 원정대 경험치',0]]) {
      const row=tables.SettlementRuleData.find(r=>r.ruleId===id);if(!row)continue;
      const holder=document.createElement('span');field($('progressionEditor'),label,editor(holder,'SettlementRuleData',row,'numberValue',label,1,min));
    }
    for(const row of tables.PromotionProgressionData) {
      const holder=document.createElement('span');field($('progressionEditor'),`${row.promotion}차 승급 후 필요 경험치 배율`,editor(holder,'PromotionProgressionData',row,'requiredExpMultiplierBp','승급 경험치 배율',10000,.01,100));
    }
    for(const row of tables.LifecycleJobData.filter(r=>r.jobKind==='PROMOTE')) {
      const details=document.createElement('details'),summary=document.createElement('summary');summary.textContent=`${Number(row.promotion)+1}차 승급`;details.append(summary);details.open=true;
      for(const [col,label,div] of [['goldCost','메소',1],['durationMs','소요 시간 (시간)',3600000]]) {
        const holder=document.createElement('span');field(details,label,editor(holder,'LifecycleJobData',row,col,label,div));
      }
      const themes=['숲','유적','설원','용암','수중'];
      for(let i=1;i<=5;i++) if(row['cost'+i+'Id']) {
        const holder=document.createElement('span');field(details,themes[i-1]+' 정수 재료',editor(holder,'LifecycleJobData',row,'cost'+i+'Amount','승급 재료 수량'));
      } $('costEditor').append(details);
    }
    const mana=tables.SettlementRuleData.find(r=>r.ruleId==='MANA_STONE_EXCHANGE_RATES');
    field($('mesoEditor'),'하급 마나석 1개 환전 메소',numeric('마나석 환전 단가',JSON.parse(mana.jsonValue).low_mana_stone,v=>{const rates=JSON.parse(mana.jsonValue);rates.low_mana_stone=v;mana.jsonValue=JSON.stringify(rates);}));
    assumption('mesoEditor','baseMeso','탐험당 기본 메소 가정',0,1000000);
    assumption('mesoEditor','mana','탐험당 하급 마나석 가정',0,10000);
  }
  function renderMonsters() {
    $('monsterEditor').replaceChildren();const q=$('monsterSearch').value.trim().toLowerCase();
    for(const row of tables.MonsterFullData.filter(r=>r.monsterKind!=='BOSS' && (r.displayName+r.monsterId).toLowerCase().includes(q))) {
      const tr=document.createElement('tr'); for(const value of [row.displayName,row.monsterKind==='ELITE'?'정예':'일반']) {const td=document.createElement('td');td.textContent=value;tr.append(td);}
      for(const g of Object.keys(gradeNames)) { const td=document.createElement('td');editor(td,'MonsterFullData',row,'experience'+g,row.displayName+' '+gradeNames[g]+' 경험치');tr.append(td); } $('monsterEditor').append(tr);
    }
  }
  function draw() {
    if(!draft || !$('overview').classList.contains('active')) return;
    const c=$('growthChart'), ctx=c.getContext('2d'), w=c.clientWidth, h=320, ratio=window.devicePixelRatio||1;
    if(!w)return;c.width=w*ratio;c.height=h*ratio;ctx.scale(ratio,ratio);
    const key=$('metric').value, max=Math.max(1,...current.rows.map(r=>r[key]),...draft.rows.map(r=>r[key]));
    const left=64,right=w-18,top=16,bottom=h-35;
    ctx.font='11px "Malgun Gothic", sans-serif';ctx.textAlign='right';ctx.textBaseline='middle';
    for(let i=0;i<=4;i++){ const y=bottom-(bottom-top)*i/4;ctx.strokeStyle='#e8eef2';ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.fillStyle='#7a8c9a';ctx.fillText(fmt(max*i/4),left-10,y); }
    ctx.textAlign='center';for(let i=0;i<=4;i++)ctx.fillText(Math.round(a.days*i/4)+'일',left+(right-left)*i/4,h-12);
    for(const [result,color,width] of [[current,'#a6b7c5',3],[draft,'#168b80',2.5]]) {ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();result.rows.forEach((r,i)=>{const x=left+(right-left)*r.day/a.days,y=bottom-(bottom-top)*r[key]/max;i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();}
    $('chartTitle').textContent=$('metric').selectedOptions[0].textContent;
    $('chartNote').textContent=key==='growth'?'성장 단계 = 승급 횟수 × 9 + 현재 레벨. 승급 후 초기화된 레벨을 이어서 표시합니다.':'동일한 플레이 가정에서 현재 DB와 조정안을 비교합니다.';
  }
  function readDay(){const day=Math.min(a.days,Number($('daySlider').value)), r=draft.rows[day],b=current.rows[day];$('dayReadout').textContent=`${day}일차 · 조정안 ${r.promotion}차 ${r.level}레벨 / 현재 DB ${b.promotion}차 ${b.level}레벨 · 원정대 ${r.expeditionLevel}레벨 · ${fmt(r.gold)} 메소 · 탐험 ${fmt(r.runs)}회${r.waiting?' · 승급 대기 중':r.blocked?' · 승급 비용 부족':''}`;}
  function refresh() {
    current=M.simulate(base,a);draft=M.simulate(tables,a);const last=draft.rows.at(-1),first=draft.events.find(e=>e.text.includes('10레벨'));
    $('metrics').innerHTML=[['첫 10레벨까지',first?first.day+'일':'기간 내 미도달','현재 플레이 가정 기준'],[a.days+'일 후 성장',last.promotion+'차 '+last.level+'레벨',last.blocked?'승급 비용 확보 필요':last.waiting?'승급 완료 대기':'경험치와 승급 비용 반영'],['누적 탐험',fmt(last.runs)+'회','승급 대기 중 탐험 제외']].map(([l,v,s])=>`<div class="metric"><small>${l}</small><strong>${v}</strong><span>${s}</span></div>`).join('');
    $('milestones').innerHTML=draft.events.slice(0,10).map(e=>`<div class="milestone"><strong>${e.day}일차</strong>${e.text}</div>`).join('')||'<p class="muted">아직 10레벨에 도달하지 못합니다. 경험치 수입과 플레이 횟수를 살펴보세요.</p>';
    const g=draft.grades[0];$('sources').innerHTML=[['몬스터 사냥',g.monster],['채광',g.mining],['보스 처치',g.boss]].map(([label,n])=>`<div class="bar-row"><div class="bar-label"><span>${label}</span><strong>${fmt(n)}</strong></div><div class="bar-track"><div class="bar-fill" style="width:${g.total?n/g.total*100:0}%"></div></div></div>`).join('');
    $('retention').textContent=`평균 ${fmt(g.total)} 누적 → ${fmt(g.granted)} 정산 · ${fmt(g.lost)} 손실`;
    $('daySlider').max=a.days;if(Number($('daySlider').value)>a.days)$('daySlider').value=a.days;
    const changes=M.overlay(base,tables,BALANCE_DATA.snapshotId).changes.length;$('changes').textContent=changes?`${changes}개 데이터 값을 조정했습니다`:'현재 DB와 같은 수치입니다';draw();readDay();
  }
  function download(name,text,type){const url=URL.createObjectURL(new Blob([text],{type})),link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  // Calibrated per-profile inputs from the ev_model projection replace hand-entered runs/day and grade entry days.
  const calibration=BALANCE_DATA.calibration;
  if(calibration && calibration.profiles && calibration.profiles.length) {
    const pick=document.createElement('select');pick.setAttribute('aria-label','보정 프로필');
    const manual=document.createElement('option');manual.value='';manual.textContent='직접 입력';pick.append(manual);
    for(const p of calibration.profiles){const o=document.createElement('option');o.value=p.id;o.textContent=p.label||p.id;pick.append(o);}
    pick.onchange=()=>{
      const p=calibration.profiles.find(x=>x.id===pick.value);if(!p){$('status').textContent='플레이 가정을 직접 입력합니다.';return;}
      for(const key of ['runs','midDay','highDay','topDay','safe']) if(Number.isFinite(p[key])) a[key]=p[key];
      if(a.safe+a.emergency>100) a.emergency=100-a.safe;
      $('assumptions').replaceChildren();$('detailAssumptions').replaceChildren();renderAssumptions();field($('assumptions'),'보정 프로필',pick);refresh();
      $('status').textContent=`기대값 모델 보정값(${calibration.source}) — ${p.label||p.id}: 하루 ${a.runs}회, 중급 ${a.midDay}일·상급 ${a.highDay}일·최상급 ${a.topDay}일`;
    };
    field($('assumptions'),'보정 프로필',pick);
  }
  function renderAssumptions() {
  for(const args of [['days','관찰 기간 (일)',1,365],['runs','하루 탐험 횟수',0,100],['safe','정상 탈출 비율 (%)',0,100],['emergency','비상 탈출 비율 (%)',0,100]])assumption('assumptions',...args);
  for(const args of [['manaRank','마나석 가방 순위 (11부터 제외)',1,100],['materialRank','승급 재료 가방 순위 가정',1,100],['kills','탐험당 일반 몬스터 처치',0,1000],['elites','탐험당 정예 몬스터 처치',0,100],['mines','탐험당 채광 완료',0,100],['score','미니게임 점수 (%)',0,100],['bossRate','탐험당 보스 처치율 (%)',0,100],['material','각 승급 재료 수입 / 탐험',0,100,.1],['midDay','중급 진입 가정 (일)',1,366],['highDay','상급 진입 가정 (일)',1,366],['topDay','최상급 진입 가정 (일)',1,366]])assumption('detailAssumptions',...args);
  const tier=document.createElement('select');tier.setAttribute('aria-label','보스 종류');for(const [v,l] of [['Standard','일반'],['Empowered','강화'],['Hidden','히든'],['Dimensional','차원']]){const o=document.createElement('option');o.value=v;o.textContent=l;tier.append(o);}tier.value=a.bossTier;tier.onchange=()=>{a.bossTier=tier.value;refresh();};field($('detailAssumptions'),'보스 종류',tier);
  }
  renderAssumptions();
  document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tab,[data-tab]').forEach(e=>e.classList.remove('active'));b.classList.add('active');$(b.dataset.tab).classList.add('active');draw();});
  $('monsterSearch').oninput=renderMonsters;$('metric').onchange=draw;$('daySlider').oninput=readDay;window.addEventListener('resize',draw);
  $('reset').onclick=()=>{tables=M.clone(base);renderEditors();refresh();$('status').textContent='데이터 조정안을 현재 DB로 초기화했습니다. 플레이 가정은 유지합니다.';};
  $('export').onclick=()=>{const o=M.overlay(base,tables,BALANCE_DATA.snapshotId);if(!o.changes.length||o.changes.length>200){$('status').textContent='조정안은 변경한 데이터 셀 1~200개가 있어야 저장할 수 있습니다.';return;}download('밸런스_조정안.json',JSON.stringify(o,null,2),'application/json');$('status').textContent='조정안을 저장했습니다. 게임 DB에는 아직 적용되지 않았습니다.';};
  $('csv').onclick=()=>download('날짜별_성장_예상.csv','\ufeff날짜,승급,캐릭터레벨,원정대레벨,남은메소,누적지급경험치,손실경험치,탐험횟수\r\n'+draft.rows.map(r=>[r.day,r.promotion,r.level,r.expeditionLevel,Math.round(r.gold),Math.round(r.xp),Math.round(r.lost),r.runs].join(',')).join('\r\n'),'text/csv;charset=utf-8');
  $('date').textContent='입력 자료 '+BALANCE_DATA.generatedAt.slice(0,10);renderEditors();refresh();
})();
