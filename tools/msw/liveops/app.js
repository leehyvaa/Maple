'use strict';
const A=LiveOpsAnalysis,$=id=>document.getElementById(id);
let collection=new A.Collection(),selected=null,rows=[],detailRows=[],flags=[],itemRows=[],page=0,sortKey='profileCode',direction=1;
let savedLimits={},monitor={},content={rows:[]},durable={};
const write=(id,value)=>$(id).textContent=typeof value==='string'?value:JSON.stringify(value,null,2);
function download(name,text,type){const url=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function load(text){for(const doc of A.parseDocuments(text))collection.ingest(doc);page=0;render();}
function scopeOptions(){const old=$('scope').value,scopes=collection.scopes();$('scope').replaceChildren();for(const s of scopes){const o=document.createElement('option');o.value=s;o.textContent=s;$('scope').append(o);}if(scopes.includes(old))$('scope').value=old;}
function limits(){const value=$('threshold').value;return value===''?{...savedLimits}:{...savedLimits,[$('field').value]:Number(value)};}
function table(id,data,columns,select){const t=$(id);t.replaceChildren();const head=document.createElement('thead'),tr=document.createElement('tr');for(const [key,title]of columns){const th=document.createElement('th');th.textContent=title;if(id==='accounts')th.onclick=()=>{direction=sortKey===key?-direction:1;sortKey=key;renderRows();};tr.append(th);}head.append(tr);t.append(head);const body=document.createElement('tbody');for(const row of data){const tr=document.createElement('tr');for(const [key]of columns){const td=document.createElement('td');let value=row[key];if(key==='observedAtUtcMs'&&Number.isFinite(value))value=new Date(value).toLocaleString('ko-KR');if(key==='profileCode'&&select){const b=document.createElement('button');b.textContent=value;b.onclick=()=>select(row);td.append(b);}else td.textContent=value===undefined||value===null?'':typeof value==='object'?JSON.stringify(value):String(value);tr.append(td);}body.append(tr);}t.append(body);}
function render(){scopeOptions();const incomplete=collection.incomplete();write('status',`계정 관측 ${collection.exports.size}건 · 목록 페이지 ${collection.directories.size}개 · 미완성 내보내기 ${incomplete.length}개`);
 const scans=new Map();for(const d of collection.directories.values()){const g=scans.get(d.scanId)||{pages:[],stores:new Set(),last:null};g.pages.push(d.page);for(const r of d.rows)g.stores.add(r.storageId);if(d.enumerationComplete)g.last=d.page;scans.set(d.scanId,g);}
 write('coverage',{directoryScans:[...scans].map(([id,g])=>({id,pages:g.pages.length,stores:g.stores.size,allPagesPresent:g.last!==null&&Array.from({length:g.last},(_,i)=>i+1).every(p=>g.pages.includes(p))})),incomplete,
 note:'목록 완주와 계정 상세 수집 완료는 다릅니다. 결과는 가져온 계정만 분석합니다.'});

 write('other',[...collection.cases,...collection.other.filter(d=>!['DE_ACCOUNT_JOURNAL','DE_ACCOUNT_ACTIVITY'].includes(d.kind))]);renderRows();}
function renderDirectory(){const scope=$('scope').value;const directoryRows=[...collection.directories.values()].filter(d=>!scope||scope===d.worldId+'/'+d.environment).flatMap(d=>d.rows.map(r=>({...r,environment:d.environment,observedAtUtcMs:d.observedAtUtcMs})));table('directory',directoryRows.slice(-1000),[['storageId','저장소 코드'],['expeditionName','탐험대'],['gold','골드'],['identityVerified','소유자 확인'],['status','읽기 상태'],['environment','환경']]);}
function renderRows(){renderDirectory();const source=collection.latest($('scope').value),q=$('search').value.toLocaleLowerCase(),field=$('field').value,l=limits();
 const min=$('min').value,max=$('max').value;rows=source.map(r=>({...A.summary(r,l),value:A.valueAt(r,field),record:r})).filter(r=>(!q||(r.profileCode+' '+r.name).toLocaleLowerCase().includes(q))&&(!$('onlyFlags').checked||r.findings>0)
 &&(min===''||(typeof r.value==='number'&&r.value>=Number(min)))&&(max===''||(typeof r.value==='number'&&r.value<=Number(max))));
 rows.sort((a,b)=>{const av=a[sortKey],bv=b[sortKey];if(av==null)return bv==null?0:1;if(bv==null)return -1;return direction*(typeof av==='number'&&typeof bv==='number'?av-bv:String(av).localeCompare(String(bv),'ko',{numeric:true}));});
 flags=rows.flatMap(r=>A.findings(r.record,l));page=Math.min(page,Math.max(0,Math.ceil(rows.length/100)-1));
 table('accounts',rows.slice(page*100,(page+1)*100),[['profileCode','계정 코드'],['name','탐험대'],['gold','골드'],['characters','대원 수'],['equipment','장비 수'],['value','선택한 항목'],['findings','검토 항목'],['complete','수집 완전성'],['observedAtUtcMs','관측 시각']],r=>select(r.record));
 write('page',`${page+1} / ${Math.max(1,Math.ceil(rows.length/100))} · ${rows.length}계정`);$('prev').disabled=page===0;$('next').disabled=(page+1)*100>=rows.length;
 write('stats',A.stats(rows.map(r=>r.record),field));
 if(selected&&!source.some(r=>r.exportId===selected.exportId)){selected=null;write('selection','계정을 선택하세요.');$('details').replaceChildren();write('findings','');write('diff','');}
 if(selected)renderDetails();renderCollections();write('usage',A.usage([...collection.samples.values()],$('scope').value));renderMonitoring();renderDurable();
 content=A.contentStats(rows.map(r=>r.record));write('contentCoverage',content.coverage+' 읽지 못한 계정: '+content.unavailableAccounts);table('contentStats',content.rows,[['dungeonId','던전'],['contentVersion','콘텐츠 버전'],['balanceVersion','밸런스 버전'],['retainedSettlements','보존 정산 수'],['successes','성공'],['escapes','탈출'],['failures','실패'],['unknown','미상'],['successRate','성공률'],['rewardGold','기록된 골드 보상']]);}
function renderMonitoring(){monitor=A.monitoring([...collection.samples.values()],$('scope').value);write('monitorCoverage',monitor.coverage);write('alerts',monitor.alerts);write('cohorts',monitor.cohorts);table('quality',monitor.operations,[['operation','업무'],['code','결과'],['successes','성공'],['failures','실패'],['failureRate','실패율'],['meanMs','평균 ms'],['p95UpperBoundMs','p95 구간 상한 ms']]);}
function select(r){selected=r;write('selection',`${r.profileCode} · ${r.environment} · ${new Date(r.observedAtUtcMs).toLocaleString('ko-KR')} · ${r.coverage}`);
 $('domain').replaceChildren();for(const k of Object.keys(r.domains)){const o=document.createElement('option');o.value=k;o.textContent=k+' / '+r.domains[k].status;$('domain').append(o);}
 $('baseline').replaceChildren();const none=document.createElement('option');none.value='';none.textContent='비교하지 않음';$('baseline').append(none);
 for(const b of collection.snapshots($('scope').value).filter(x=>x.profileCode===r.profileCode&&x.exportId!==r.exportId&&x.observedAtUtcMs<=r.observedAtUtcMs).sort((a,b)=>b.observedAtUtcMs-a.observedAtUtcMs)){const o=document.createElement('option');o.value=b.exportId;o.textContent=new Date(b.observedAtUtcMs).toLocaleString('ko-KR');$('baseline').append(o);}
 $('paths').replaceChildren();for(const path of Object.keys(A.flatten(r)).slice(0,10000)){const o=document.createElement('option');o.value=path;$('paths').append(o);}renderDetails();}
function renderDetails(){if(!selected)return;const q=$('detailSearch').value.toLowerCase();detailRows=Object.entries(A.flatten(selected.domains[$('domain').value])).map(([field,value])=>({field,value})).filter(r=>(r.field+' '+String(r.value)).toLowerCase().includes(q));table('details',detailRows.slice(0,3000),[['field','필드'],['value','저장된 값']]);write('findings',A.findings(selected,limits()));const base=collection.exports.get($('baseline').value);write('diff',base?{note:'변화량은 수입·소비 내역이 아닙니다. 두 관측 사이의 순변화입니다.',changes:A.compare(base,selected)}:'이전 관측을 선택하면 차이를 표시합니다.');}
function renderCollections(){itemRows=A.collectionRows(rows.map(r=>r.record),$('collectionPath').value,$('collectionField').value);itemRows.sort((a,b)=>a.value==null?1:b.value==null?-1:typeof a.value==='number'&&typeof b.value==='number'?b.value-a.value:String(b.value).localeCompare(String(a.value),'ko',{numeric:true}));table('collectionTable',itemRows.slice(0,1000),[['profileCode','계정'],['id','항목 ID'],['value','정렬 항목 값'],['record','저장된 항목']]);}
function renderDurable(){durable=A.durableAnalysis(collection.other,$('scope').value);write('durableCoverage',durable.coverage);write('durableDaily',durable.daily);write('durableCohorts',durable.cohorts);table('durableEconomy',durable.economy,[['path','재화 항목'],['inflow','증가 합계'],['outflow','감소 합계'],['transactions','변경 거래 수']]);}
function guarded(fn){return async()=>{try{await fn();}catch(e){write('status','오류: '+e.message);}};}
$('files').onchange=guarded(async()=>{for(const f of $('files').files){if(f.size>50_000_000)throw Error('파일은 50 MB 이하로 나누어 주세요.');load(await f.text());}$('files').value='';});
$('import').onclick=guarded(()=>{load($('paste').value);$('paste').value='';});
$('save').onclick=()=>download('liveops-analysis.json',JSON.stringify({kind:'DE_LIVEOPS_BUNDLE',schemaVersion:1,documents:collection.documents()},null,2),'application/json');
$('clear').onclick=()=>{collection=new A.Collection();selected=null;$('paste').value='';$('details').replaceChildren();write('selection','계정을 선택하세요.');write('findings','');write('diff','');render();};
$('csv').onclick=()=>download('accounts.csv',A.csv(rows.map(({record,...r})=>r)),'text/csv;charset=utf-8');
$('flagsCsv').onclick=()=>download('findings.csv',A.csv(flags),'text/csv;charset=utf-8');
$('detailCsv').onclick=()=>download('account-fields.csv',A.csv(detailRows),'text/csv;charset=utf-8');
$('collectionApply').onclick=renderCollections;
$('collectionCsv').onclick=()=>download('collection.csv',A.csv(itemRows),'text/csv;charset=utf-8');
$('contentCsv').onclick=()=>download('content-results.csv',A.csv(content.rows),'text/csv;charset=utf-8');
$('usageCsv').onclick=()=>download('response-counts.csv',A.csv(A.usage([...collection.samples.values()],$('scope').value).operations),'text/csv;charset=utf-8');
for(const [id,key]of [['alertsCsv','alerts'],['latencyCsv','operations'],['activityCsv','activity'],['cohortCsv','cohorts'],['economyCsv','transactions'],['costCsv','costs']])$(id).onclick=()=>download(key+'.csv',A.csv(monitor[key]||[]),'text/csv;charset=utf-8');
$('targetsSave').onclick=guarded(()=>{const plan=A.targetCommands(rows.map(r=>r.record),$('mailTemplate').value,$('targetCase').value);download('compensation-targets.json',JSON.stringify(plan,null,2),'application/json');write('targetStatus',`${plan.targets.length}계정 · ${plan.commands.length}개 준비 명령. 게임에서 대상과 보상을 검토하세요.`);});
$('rulesApply').onclick=guarded(()=>{savedLimits=A.validateSettings({kind:'DE_ANALYSIS_SETTINGS',schemaVersion:1,limits:JSON.parse($('rules').value)}).limits;renderRows();});
$('rulesSave').onclick=()=>download('analysis-settings.json',JSON.stringify({kind:'DE_ANALYSIS_SETTINGS',schemaVersion:1,limits:savedLimits},null,2),'application/json');
$('rulesFile').onchange=guarded(async()=>{const file=$('rulesFile').files[0];if(!file)return;if(file.size>100000)throw Error('설정 파일이 너무 큽니다.');const settings=A.validateSettings(JSON.parse(await file.text()));savedLimits=settings.limits;$('rules').value=JSON.stringify(savedLimits,null,2);renderRows();$('rulesFile').value='';});
for(const [id,key]of [['journalCsv','transactions'],['durableActivityCsv','activity'],['durableCohortCsv','cohorts']])$(id).onclick=()=>download('durable-'+key+'.csv',A.csv(durable[key]||[]),'text/csv;charset=utf-8');
for(const id of ['scope','search','onlyFlags','field','min','max','threshold'])$(id).oninput=()=>{page=0;renderRows();};
for(const id of ['domain','detailSearch','baseline'])$(id).oninput=renderDetails;
$('prev').onclick=()=>{page--;renderRows();};$('next').onclick=()=>{page++;renderRows();};render();
