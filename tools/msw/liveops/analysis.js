/* Offline data processing. No network, credentials, database writes, or executable imports. */
(function (root) {
 'use strict';
 const own=(o,k)=>o!==null && typeof o==='object' && Object.hasOwn(o,k);
 const object=o=>o!==null && typeof o==='object' && !Array.isArray(o);
 const domains=['PlayerCore','Characters','Squads','ActiveRun','Resources','Inventory','PendingJobs','RunHistory','QuestProgress','AchievementProgress','GeneralMail','GameplayFactOutbox','League'];
 function parseDocuments(text) {
   // Accept pretty JSON, NDJSON, or adjacent copied JSON objects without splitting strings.
   if(text.length>50_000_000) throw Error('파일은 50 MB 이하로 나누어 주세요.');
   const out=[]; let start=-1,depth=0,quoted=false,escape=false;
   for(let i=0;i<text.length;i++) {
     const c=text[i];
     if(start<0) { if(/\s|\uFEFF/.test(c))continue; if(c!=='{'&&c!=='[')throw Error('JSON 형식만 가져올 수 있습니다.'); start=i; }
     if(quoted) { if(escape)escape=false; else if(c==='\\')escape=true; else if(c==='"')quoted=false; continue; }
     if(c==='"')quoted=true;
     else if(c==='{'||c==='[')depth++;
     else if(c==='}'||c===']') {
       depth--; if(depth<0)throw Error('JSON 괄호가 맞지 않습니다.');
       if(depth===0) {const v=JSON.parse(text.slice(start,i+1));out.push(...(Array.isArray(v)?v:[v]));start=-1;}
     }
   }
   if(start>=0)throw Error('복사한 JSON이 중간에 잘렸습니다.');
   return out;
 }
 class Collection {
   constructor(){this.parts=new Map();this.exports=new Map();this.directories=new Map();this.samples=new Map();this.cases=[];this.other=[];this.bytes=0;}
   ingest(doc) {
     if(!object(doc))throw Error('보고서 객체가 필요합니다.');
     if(doc.kind==='DE_ACCOUNT_EXPORT_PART') {
       if(doc.schemaVersion!==1||doc.encoding!=='UTF8_HEX'||typeof doc.exportId!=='string'||!Number.isInteger(doc.total)||doc.total<1||doc.total>500
         ||!Number.isInteger(doc.page)||doc.page<1||doc.page>doc.total||typeof doc.data!=='string'||doc.data.length>9000||!/^(?:[0-9a-f]{2})+$/.test(doc.data))throw Error('내보내기 조각 형식이 잘못되었습니다.');
       let group=this.parts.get(doc.exportId);
       if(!group){group={total:doc.total,pages:new Map()};this.parts.set(doc.exportId,group);}
       if(group.total!==doc.total)throw Error('같은 내보내기의 총 페이지 수가 다릅니다.');
       if(group.pages.has(doc.page)&&group.pages.get(doc.page)!==doc.data)throw Error('같은 페이지의 내용이 충돌합니다.');
       if(!group.pages.has(doc.page)) {this.reserve(doc.data.length);group.pages.set(doc.page,doc.data);}
       if(group.pages.size===group.total&&!this.exports.has(doc.exportId)) {
         const hex=Array.from({length:group.total},(_,i)=>group.pages.get(i+1)).join('');
         const bytes=Uint8Array.from(hex.match(/../g),h=>parseInt(h,16));
         const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
         if(data.exportId!==doc.exportId)throw Error('조각과 보고서의 ID가 다릅니다.');
         this.ingest(data);
       }
       return;
     }
     if(doc.kind==='DE_ACCOUNT_EXPORT') {
       if(doc.schemaVersion!==1||typeof doc.exportId!=='string'||!doc.exportId||typeof doc.profileCode!=='string'||!doc.profileCode
         ||!['MAKER','PUBLISHED'].includes(doc.environment)||typeof doc.worldId!=='string'||!doc.worldId
         ||!Number.isFinite(doc.observedAtUtcMs)||!object(doc.domains))throw Error('계정 보고서 필수 항목을 확인하세요.');
       const existing=this.exports.get(doc.exportId);
       if(existing&&JSON.stringify(existing)!==JSON.stringify(doc))throw Error('같은 내보내기 ID의 내용이 다릅니다.');
       if(!existing){this.reserve(JSON.stringify(doc).length);this.exports.set(doc.exportId,doc);}
       return;
     }
     if(doc.kind==='DE_ACCOUNT_DIRECTORY') {
       if(doc.rows===undefined||(object(doc.rows)&&Object.keys(doc.rows).length===0))doc.rows=[];
       if(typeof doc.scanId!=='string'||!Number.isInteger(doc.page)||doc.page<1||!Array.isArray(doc.rows))throw Error('목록 페이지가 잘못되었습니다.');
       const key=doc.scanId+':'+doc.page,existing=this.directories.get(key);
       if(existing&&JSON.stringify(existing)!==JSON.stringify(doc))throw Error('목록 페이지가 충돌합니다.');
       if(!existing){this.reserve(JSON.stringify(doc).length);this.directories.set(key,doc);} return;
     }
     if(doc.kind==='DE_LIVEOPS_BUNDLE'&&doc.schemaVersion===1&&(doc.documents===undefined||Array.isArray(doc.documents)||object(doc.documents))) {for(const v of Object.values(doc.documents||{}))this.ingest(v);return;}
     if(doc.kind==='DE_LIVEOPS_HEALTH'&&doc.sampleId){const existing=this.samples.get(doc.sampleId);if(existing&&JSON.stringify(existing)!==JSON.stringify(doc))throw Error('같은 사용량 표본 ID가 충돌합니다.');if(!existing){this.reserve(JSON.stringify(doc).length);this.samples.set(doc.sampleId,doc);}return;}
     this.reserve(JSON.stringify(doc).length);
     if(doc.kind==='DE_OPERATIONS_CASES'||doc.kind==='DE_LIVEOPS_HEALTH'||(doc.schemaVersion===1&&doc.id&&doc.kind))this.cases.push(doc);
     else this.other.push(doc);
   }
   reserve(bytes){if(this.bytes+bytes>100_000_000)throw Error('분석 메모리가 100 MB를 넘었습니다. 파일을 나누어 분석하세요.');this.bytes+=bytes;}
   scopes(){return [...new Set([...this.exports.values(),...this.directories.values(),...this.samples.values(),...this.cases].filter(r=>r.worldId&&r.environment).map(r=>r.worldId+'/'+r.environment))].sort();}
   documents(){const partial=[];for(const [exportId,g]of this.parts)if(!this.exports.has(exportId))for(const [page,data]of g.pages)partial.push({kind:'DE_ACCOUNT_EXPORT_PART',schemaVersion:1,exportId,page,total:g.total,encoding:'UTF8_HEX',data});return [...this.exports.values(),...this.directories.values(),...this.samples.values(),...this.cases,...this.other,...partial];}
   incomplete(){return [...this.parts].filter(([,g])=>g.pages.size<g.total).map(([id,g])=>({id,received:g.pages.size,total:g.total}));}
   snapshots(scope){return [...this.exports.values()].filter(r=>!scope||scope===r.worldId+'/'+r.environment);}
   latest(scope){const m=new Map();for(const r of this.snapshots(scope)){const k=r.worldId+'/'+r.environment+'/'+r.profileCode;if(!m.has(k)||m.get(k).observedAtUtcMs<r.observedAtUtcMs)m.set(k,r);}return [...m.values()];}
 }
 function data(r,key){const d=r.domains[key];return d?.status==='READABLE'&&object(d.data)?d.data:null;}
 function entries(v){return object(v)||Array.isArray(v)?Object.entries(v).filter(([k])=>k!=='schemaVersion'):[];}
 function flatten(value,path='',out=Object.create(null),depth=0,budget={count:0}) {
   if(depth>30){out[path]='[깊이 제한]';return out;}
   if(value===null||typeof value!=='object'){out[path]=value;return out;}
   for(const [k,v] of Object.entries(value)){if(budget.count++>=30000)break;flatten(v,path?path+'.'+k:k,out,depth+1,budget);}return out;
 }
 function valueAt(r,path){const parts=path.split('.');if(r?.kind==='DE_ACCOUNT_EXPORT'&&parts[0]==='domains'&&parts[2]==='data'&&r.domains[parts[1]]?.status!=='READABLE')return undefined;return parts.reduce((v,k)=>own(v,k)?v[k]:undefined,r);}
 function findings(r,limits={}) {
   const out=[]; const add=(severity,rule,path,detail)=>out.push({profileCode:r.profileCode,severity,rule,path,detail});
   for(const key of domains){const d=r.domains[key];if(!d||d.status!=='READABLE')add('확인 필요','DOMAIN_UNAVAILABLE',key,d?.status||'NOT_EXPORTED');}
   const core=data(r,'PlayerCore'),res=data(r,'Resources'),inv=data(r,'Inventory'),chars=data(r,'Characters'),squads=data(r,'Squads');
   if(core&&core.ownerProfileCode!==r.profileCode)add('오류','OWNER_MISMATCH','PlayerCore.ownerProfileCode','보고서 계정과 저장된 소유자가 다릅니다.');
   const count=(v,path)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<0||!Number.isInteger(v))add('오류','INVALID_COUNT',path,String(v));};
   if(res){if(own(res,'gold'))count(res.gold,'Resources.gold');for(const [k,v] of entries(res.wallet))count(v,'Resources.wallet.'+k);}
   if(inv){for(const [k,v] of entries(inv.stackables)){if(typeof v==='number')count(v,'Inventory.stackables.'+k);else if(object(v)&&own(v,'quantity'))count(v.quantity,'Inventory.stackables.'+k+'.quantity');}}
   const roster=chars?.characters;
   // Cross-domain observations are not atomic; missing references always require a fresh inspection.
   if(squads&&roster){for(const [id,squad]of entries(squads.squads))for(const [,member]of entries(squad?.memberIds))if(typeof member==='string'&&!own(roster,member))add('확인 필요','SQUAD_MEMBER_MISSING','Squads.squads.'+id+'.memberIds',member+' / 재조회로 관측 시차를 확인하세요.');}
   if(squads&&typeof squads.activeSquadId==='string'&&!entries(squads.squads).some(([,s])=>s?.squadId===squads.activeSquadId))add('확인 필요','ACTIVE_SQUAD_MISSING','Squads.activeSquadId',squads.activeSquadId);
   const seen=new Set();
   for(const [id,item] of entries(inv?.items)){
     if(!object(item))continue;
     if(item.itemInstanceId&&item.itemInstanceId!==id)add('확인 필요','ITEM_KEY_MISMATCH','Inventory.items.'+id,'키와 인스턴스 ID 불일치');
     if(item.itemInstanceId&&seen.has(item.itemInstanceId))add('오류','DUPLICATE_ITEM_ID','Inventory.items.'+id,item.itemInstanceId);
     if(item.itemInstanceId)seen.add(item.itemInstanceId);
   }
   for(const [id,c] of entries(roster)){if(!object(c))continue;if(own(c,'level')&&(typeof c.level!=='number'||c.level<1||!Number.isInteger(c.level)))add('오류','INVALID_LEVEL','Characters.characters.'+id+'.level',String(c.level));}
   // Only explicit catalog-independent constraints are errors. Age/wealth thresholds are review hints.
   for(const [path,limit] of Object.entries(limits)){
     const v=valueAt(r,path);if(typeof v==='number'&&Number.isFinite(limit)&&v>limit)add('확인 필요','CUSTOM_THRESHOLD',path,`${v} > ${limit}`);
   }
   const jobs=data(r,'PendingJobs');
   for(const [id,j] of entries(jobs?.jobs))if(object(j)&&['BLOCKED','FAILED','ERROR'].includes(j.state))add('확인 필요','JOB_STATE','PendingJobs.jobs.'+id,j.state);
   for(const [id,j] of entries(res?.financialOps))if(object(j)&&j.marketAckPending===true)add('확인 필요','PENDING_MARKET_ACK','Resources.financialOps.'+id,'시장 원장·처리 시각과 함께 확인. 중복 지급 근거로 사용하지 마세요.');
   if(!r.complete)add('안내','PARTIAL_EXPORT','complete','일부 도메인을 읽지 못한 보고서입니다.');
   return out;
 }
 function summary(r,limits){const c=data(r,'PlayerCore'),v=data(r,'Resources'),ch=data(r,'Characters'),inv=data(r,'Inventory');return {
   profileCode:r.profileCode,name:c?.expeditionName??'',observedAtUtcMs:r.observedAtUtcMs,gold:typeof v?.gold==='number'?v.gold:null,
   characters:ch?entries(ch.characters).length:null,equipment:inv?entries(inv.items).length:null,
   findings:findings(r,limits).filter(x=>x.severity!=='안내').length,complete:r.complete===true,
   exportId:r.exportId,environment:r.environment};}
 function stats(rows,path){const values=rows.map(r=>valueAt(r,path)).filter(v=>typeof v==='number'&&Number.isFinite(v)).sort((a,b)=>a-b);
   const sum=values.reduce((a,b)=>a+b,0),q=p=>values.length?values[Math.floor((values.length-1)*p)]:null;
   return {field:path,observations:rows.length,numericCount:values.length,unavailable:rows.length-values.length,sum:values.length?sum:null,
     mean:values.length?sum/values.length:null,min:q(0),median:q(.5),p95:q(.95),max:q(1)};
 }
 function compare(a,b){if(a.worldId!==b.worldId||a.environment!==b.environment||a.profileCode!==b.profileCode)throw Error('같은 월드·환경·계정의 관측만 비교할 수 있습니다.');
   const av=flatten(a.domains),bv=flatten(b.domains),out=[];
   for(const k of new Set([...Object.keys(av),...Object.keys(bv)]))if(av[k]!==bv[k])out.push({field:k,before:av[k],after:bv[k],delta:typeof av[k]==='number'&&typeof bv[k]==='number'?bv[k]-av[k]:null});return out;
 }
 function csv(rows){const keys=[...new Set(rows.flatMap(r=>Object.keys(r)))];const cell=v=>{let s=v==null?'':typeof v==='object'?JSON.stringify(v):String(v);if(/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};return '\uFEFF'+[keys.map(cell).join(','),...rows.map(r=>keys.map(k=>cell(r[k])).join(','))].join('\r\n');}
 function usage(samples,scope){const selected=samples.filter(s=>!scope||scope===s.worldId+'/'+s.environment),days=new Map(),people=new Map(),groups=new Map(),economy=new Map();let lost=0;
   for(const s of selected){lost+=(s.droppedProfiles||0)+(s.droppedGroups||0);for(const [profile,time]of Object.entries(s.activeProfiles||{})){if(!Number.isFinite(time))continue;const day=new Date(time).toISOString().slice(0,10);if(!days.has(day))days.set(day,new Set());days.get(day).add(profile);if(!people.has(profile))people.set(profile,new Set());people.get(profile).add(day);}
     for(const row of Object.values(s.groups||{})){const key=row.operation+':'+row.code;const old=groups.get(key)||{operation:row.operation,code:row.code,successes:0,failures:0};old.successes+=row.successes||0;old.failures+=row.failures||0;groups.set(key,old);}
     for(const [path,row]of Object.entries(s.economyTotals||{})){const old=economy.get(path)||{path,inflow:0,outflow:0,count:0};old.inflow+=row.inflow||0;old.outflow+=row.outflow||0;old.count+=row.count||0;economy.set(path,old);}}
   const cohort=new Map();for(const dates of people.values()){const first=[...dates].sort()[0],row=cohort.get(first)||{firstObservedDay:first,accounts:0,observedAgainD1:0,observedAgainD7:0};row.accounts++;for(const d of [1,7])if(dates.has(new Date(Date.parse(first+'T00:00:00Z')+d*86400000).toISOString().slice(0,10)))row['observedAgainD'+d]++;cohort.set(first,row);}
   return {samples:selected.length,reportedLoss:lost,coverage:'가져온 서버 응답 표본의 관측치. 미수집 시간·종료 직전·탈락 표본은 포함하지 않습니다. 첫 관측일은 가입일이 아닙니다.',
    daily:[...days].sort(([a],[b])=>a.localeCompare(b)).map(([date,set])=>({date,observedActiveAccounts:set.size})),cohorts:[...cohort.values()],operations:[...groups.values()].sort((a,b)=>b.failures-a.failures),economy:[...economy.values()]};}
 function collectionRows(reports,path,field){const rows=[];for(const report of reports)for(const [id,item]of entries(valueAt(report,path))){rows.push({profileCode:report.profileCode,id,value:field?valueAt(item,field):item,record:item});if(rows.length>=30000)return rows;}return rows;}
 const api={Collection,parseDocuments,data,entries,flatten,valueAt,findings,summary,stats,compare,csv,usage,collectionRows};
 if(typeof module!=='undefined')module.exports=api;else root.LiveOpsAnalysis=api;
})(globalThis);
