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
     if(doc?.kind==='DE_LIVEOPS_HEALTH'){doc={...doc};delete doc.transportAcknowledged;}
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
     if(doc.kind==='DE_LIVEOPS_BUNDLE'&&doc.schemaVersion===1&&(doc.documents===undefined||Array.isArray(doc.documents)||object(doc.documents))) {
       if(object(doc.analysisContext)){
         try {
           const coverage=object(doc.analysisContext.scopes)?doc.analysisContext:{scopes:{}};
           this.analysisContext=validateSettings({kind:'DE_ANALYSIS_SETTINGS',schemaVersion:1,limits:{},coverage}).coverage;
         } catch(error) { this.analysisContext={scopes:{}}; }
       }
       for(const v of Object.values(doc.documents||{}))this.ingest(v);return;}
     if(doc.kind==='DE_LIVEOPS_HEALTH'&&doc.sampleId){const existing=this.samples.get(doc.sampleId);if(existing&&JSON.stringify(existing)!==JSON.stringify(doc))throw Error('같은 사용량 표본 ID가 충돌합니다.');if(!existing){this.reserve(JSON.stringify(doc).length);this.samples.set(doc.sampleId,doc);}return;}
     if(['DE_ACCOUNT_JOURNAL','DE_ACCOUNT_ACTIVITY'].includes(doc.kind)){
       if(doc.schemaVersion!==1||typeof doc.eventId!=='string'||typeof doc.profileCode!=='string'||!doc.worldId||!['MAKER','PUBLISHED'].includes(doc.environment))throw Error('영구 운영 기록의 식별자가 잘못되었습니다.');
       this.events=this.events||new Map();const key=[doc.worldId,doc.environment,doc.kind,doc.eventId].join('/');
       const raw=JSON.stringify(doc),old=this.events.get(key);if(old&&old!==raw)throw Error('영구 운영 기록 ID가 충돌합니다.');if(old)return;this.events.set(key,raw);
     }
     this.reserve(JSON.stringify(doc).length);
     if(doc.kind==='DE_OPERATIONS_CASES'||doc.kind==='DE_LIVEOPS_HEALTH'||(doc.schemaVersion===1&&doc.id&&doc.kind))this.cases.push(doc);
     else this.other.push(doc);
   }
   reserve(bytes){if(this.bytes+bytes>100_000_000)throw Error('분석 메모리가 100 MB를 넘었습니다. 파일을 나누어 분석하세요.');this.bytes+=bytes;}
   scopes(){return [...new Set([...this.exports.values(),...this.directories.values(),...this.samples.values(),...this.cases,...this.other].filter(r=>r.worldId&&r.environment).map(r=>r.worldId+'/'+r.environment))].sort();}
   documents(){const partial=[];for(const [exportId,g]of this.parts)if(!this.exports.has(exportId))for(const [page,data]of g.pages)partial.push({kind:'DE_ACCOUNT_EXPORT_PART',schemaVersion:1,exportId,page,total:g.total,encoding:'UTF8_HEX',data});return [...this.exports.values(),...this.directories.values(),...this.samples.values(),...this.cases,...this.other,...partial];}
   incomplete(){return [...this.parts].filter(([,g])=>g.pages.size<g.total).map(([id,g])=>({id,received:g.pages.size,total:g.total}));}
   snapshots(scope){return [...this.exports.values()].filter(r=>!scope||scope===r.worldId+'/'+r.environment);}
   latest(scope){const m=new Map();for(const r of this.snapshots(scope)){const k=r.worldId+'/'+r.environment+'/'+r.profileCode;if(!m.has(k)||m.get(k).observedAtUtcMs<r.observedAtUtcMs)m.set(k,r);}return [...m.values()];}
 }
 function data(r,key){const d=r.domains[key];return d?.status==='READABLE'&&object(d.data)?d.data:null;}
 function entries(v){return object(v)||Array.isArray(v)?Object.entries(v).filter(([k])=>k!=='schemaVersion'):[];}
 function characterIds(roster){const ids=new Set();for(const [,character] of entries(roster)){const id=character?.characterId;if(typeof id==='string'&&id.length>0)ids.add(id);}return ids;}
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
   const knownCharacters=characterIds(roster);
   // Cross-domain observations are not atomic; missing references always require a fresh inspection.
   if(squads&&roster){for(const [id,squad]of entries(squads.squads))for(const [,member]of entries(squad?.memberIds))if(typeof member==='string'&&!knownCharacters.has(member))add('확인 필요','SQUAD_MEMBER_MISSING','Squads.squads.'+id+'.memberIds',member+' / 재조회로 관측 시차를 확인하세요.');}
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
 function csv(rows){const keys=[...new Set(rows.flatMap(r=>Object.keys(r)))];const cell=v=>{let s=v==null?'':typeof v==='object'?JSON.stringify(v):String(v);if(typeof v!=='number'&&/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};return '\uFEFF'+[keys.map(cell).join(','),...rows.map(r=>keys.map(k=>cell(r[k])).join(','))].join('\r\n');}
 function usage(samples,scope){const selected=samples.filter(s=>!scope||scope===s.worldId+'/'+s.environment),days=new Map(),people=new Map(),groups=new Map(),economy=new Map();let lost=0;
   for(const s of selected){lost+=(s.droppedProfiles||0)+(s.droppedGroups||0);for(const [profile,time]of Object.entries(s.activeProfiles||{})){if(!Number.isFinite(time))continue;const day=new Date(time).toISOString().slice(0,10);if(!days.has(day))days.set(day,new Set());days.get(day).add(profile);if(!people.has(profile))people.set(profile,new Set());people.get(profile).add(day);}
     for(const row of Object.values(s.groups||{})){const key=row.operation+':'+row.code;const old=groups.get(key)||{operation:row.operation,code:row.code,successes:0,failures:0};old.successes+=row.successes||0;old.failures+=row.failures||0;groups.set(key,old);}
     for(const [path,row]of Object.entries(s.economyTotals||{})){const old=economy.get(path)||{path,inflow:0,outflow:0,count:0};old.inflow+=row.inflow||0;old.outflow+=row.outflow||0;old.count+=row.count||0;economy.set(path,old);}}
   const cohort=new Map();for(const dates of people.values()){const first=[...dates].sort()[0],row=cohort.get(first)||{firstObservedDay:first,accounts:0,observedAgainD1:0,observedAgainD7:0};row.accounts++;for(const d of [1,7])if(dates.has(new Date(Date.parse(first+'T00:00:00Z')+d*86400000).toISOString().slice(0,10)))row['observedAgainD'+d]++;cohort.set(first,row);}
   return {samples:selected.length,reportedLoss:lost,coverage:'가져온 서버 응답 표본의 관측치. 미수집 시간·종료 직전·탈락 표본은 포함하지 않습니다. 첫 관측일은 가입일이 아닙니다.',
    daily:[...days].sort(([a],[b])=>a.localeCompare(b)).map(([date,set])=>({date,observedActiveAccounts:set.size})),cohorts:[...cohort.values()],operations:[...groups.values()].sort((a,b)=>b.failures-a.failures),economy:[...economy.values()]};}
 function collectionRows(reports,path,field){const rows=[];for(const report of reports)for(const [id,item]of entries(valueAt(report,path))){rows.push({profileCode:report.profileCode,id,value:field?valueAt(item,field):item,record:item});if(rows.length>=30000)return rows;}return rows;}
 function monitoring(samples,scope,options={}) {
   const selected=[...new Map(samples.filter(s=>!scope||scope===s.worldId+'/'+s.environment).map(s=>[s.sampleId||JSON.stringify(s),s])).values()];
   const operations=new Map(),transactions=new Map(),storage=new Map(),alerts=[],profiles=new Map();
   const end=Math.max(0,...selected.map(s=>s.observedAtUtcMs||0));
   const day=t=>new Date(t).toISOString().slice(0,10),person=(s,p)=>s.worldId+'/'+s.environment+'/'+p;
   for(const s of selected) {
     const totals=new Map();for(const r of Object.values(s.groups||{}))totals.set(r.operation,(totals.get(r.operation)||0)+(r.successes||0)+(r.failures||0));
     for(const r of Object.values(s.groups||{})) {
       const key=r.operation+':'+r.code,row=operations.get(key)||{operation:r.operation,code:r.code,successes:0,failures:0,latencyCount:0,latencyTotalMs:0,latencyMaxMs:0,latencyBuckets:[0,0,0,0,0,0]};
       for(const k of ['successes','failures','latencyCount','latencyTotalMs'])row[k]+=r[k]||0;
       row.latencyMaxMs=Math.max(row.latencyMaxMs,r.latencyMaxMs||0);
       row.latencyBuckets=row.latencyBuckets.map((v,i)=>v+(r.latencyBuckets?.[i]||0));operations.set(key,row);
       const total=totals.get(r.operation)||0,rate=total?(r.failures||0)/total:0;
       if((r.failures||0)>=(options.minimumFailures??5)&&rate>=(options.failureRate??.2))alerts.push({sampleId:s.sampleId,rule:'FAILURE_RATE',operation:r.operation,code:r.code,count:r.failures,rate,affectedProfiles:Object.keys(r.affectedProfiles||{}),omittedProfiles:r.omittedProfiles||0});
       if((r.latencyMaxMs||0)>(options.slowMs??3000))alerts.push({sampleId:s.sampleId,rule:'SLOW_RESPONSE',operation:r.operation,maxMs:r.latencyMaxMs});
     }
     for(const r of Object.values(s.economy||{}))if(r.observationId)transactions.set(s.worldId+'/'+s.environment+'/'+r.observationId,{...r,worldId:s.worldId,environment:s.environment});
     const st=s.storage;
     if(st){const key=s.worldId+'/'+s.environment+'/'+(st.instanceTokenKnown?st.instanceToken:'UNKNOWN')+'/'+st.generation;
       const previous=storage.get(key);if(!previous||previous.at<s.observedAtUtcMs)storage.set(key,{at:s.observedAtUtcMs,scope:key,known:st.instanceTokenKnown,snapshot:st});}
     for(const [p,t]of Object.entries(s.activeProfiles||{})) {if(!Number.isFinite(t))continue;const key=person(s,p),r=profiles.get(key)||{profileCode:p,scope:s.worldId+'/'+s.environment,days:new Set(),first:t,last:t,created:0,loads:0};r.days.add(day(t));r.first=Math.min(r.first,t);r.last=Math.max(r.last,t);profiles.set(key,r);}
     for(const [p,l]of Object.entries(s.logins||{})){if(!Number.isFinite(l.lastAtUtcMs))continue;const key=person(s,p),r=profiles.get(key)||{profileCode:p,scope:s.worldId+'/'+s.environment,days:new Set(),first:l.firstAtUtcMs,last:l.lastAtUtcMs,created:0,loads:0};r.days.add(day(l.lastAtUtcMs));r.last=Math.max(r.last,l.lastAtUtcMs);r.first=Math.min(r.first,l.firstAtUtcMs);r.loads+=l.count||0;if(l.createdAtUtcMs>0)r.created=l.createdAtUtcMs;profiles.set(key,r);}
     const loss=(s.droppedGroups||0)+(s.droppedProfiles||0)+(s.loginOmitted||0)+(s.economyOmitted||0)+(s.omittedStorageBuckets||0);
     if(loss)alerts.push({sampleId:s.sampleId,rule:'OBSERVATION_LOSS',reported:loss});
   }
   const cohorts=new Map(),activity=[];
   for(const r of profiles.values()){
     const dates=[...r.days].sort();let returns=0;for(let i=1;i<dates.length;i++)if(Date.parse(dates[i])-Date.parse(dates[i-1])>=7*86400000)returns++;
     activity.push({profileCode:r.profileCode,scope:r.scope,createdAtUtcMs:r.created||null,observedDays:dates.length,accountLoads:r.loads,firstObservedAt:r.first,lastObservedAt:r.last,inactiveDays:Math.max(0,Math.floor((end-r.last)/86400000)),observedReturnsAfter7Days:returns});
     if(!r.created)continue;
     const date=day(r.created),key=r.scope+'/'+date,row=cohorts.get(key)||{scope:r.scope,createdDay:date,knownCreatedAccounts:0,maturedD1:0,observedD1:0,maturedD7:0,observedD7:0};row.knownCreatedAccounts++;
     for(const d of [1,7]){const target=Date.parse(date)+d*86400000;if(end>=target+86400000){row['maturedD'+d]++;if(r.days.has(day(target)))row['observedD'+d]++;}}cohorts.set(key,row);
   }
   const quality=[...operations.values()].map(r=>{let count=0,p95=null;for(let i=0;i<6;i++){count+=r.latencyBuckets[i];if(p95===null&&r.latencyCount&&count>=r.latencyCount*.95)p95=[100,300,1000,3000,10000,'>10000'][i];}return {...r,failureRate:r.failures/(r.successes+r.failures||1),meanMs:r.latencyCount?r.latencyTotalMs/r.latencyCount:null,p95UpperBoundMs:p95};});
   const costs=[...storage.values()].flatMap(r=>Object.values(r.snapshot.buckets||{}).map(b=>({...b,scope:r.scope,instanceKnown:r.known,observedAtUtcMs:r.at})));
   return {coverage:'수집된 서버 표본. 미관측은 이탈 확정이 아니며 실제 가입일 없는 기존 계정은 가입 코호트에서 제외합니다. 지연은 서버 승인→응답 구간입니다. 비용은 인스턴스·세대별 최신 누계이며 플랫폼 잔액이 아닙니다.',operations:quality,transactions:[...transactions.values()],activity,cohorts:[...cohorts.values()],alerts,costs};
 }
 function targetCommands(reports,templateId,caseId) {
   if(!/^[\w-]{1,100}$/.test(templateId)||!/^[\w-]{8,64}$/.test(caseId))throw Error('템플릿 ID와 사건 ID 형식을 확인하세요.');
   const scopes=new Set(reports.map(r=>r.worldId+'/'+r.environment));if(scopes.size>1)throw Error('하나의 월드·환경만 선택하세요.');
   if(!reports.length||reports.some(r=>data(r,'PlayerCore')?.ownerProfileCode!==r.profileCode))throw Error('소유자가 확인된 계정만 보상 대상으로 추출할 수 있습니다.');
   const profiles=[...new Set(reports.map(r=>r.profileCode))];if(profiles.some(p=>!/^[\w-]{1,64}$/.test(p)))throw Error('계정 코드 형식이 잘못되었습니다.');
   const commands=[];for(let i=0;i<profiles.length;i+=20)commands.push('opsbulk prepare-profiles '+templateId+' '+caseId+' '+profiles.slice(i,i+20).join(','));
   return {kind:'DE_COMPENSATION_TARGET_PLAN',schemaVersion:1,scope:[...scopes][0],targets:profiles,commands,note:'게임에서 ProfileCode→UserId 확인 후 미리보기만 생성합니다. 우편 발송은 생성된 작업을 검토한 뒤 별도 실행하세요.'};
 }
 function validateSettings(v){if(!object(v)||v.kind!=='DE_ANALYSIS_SETTINGS'||v.schemaVersion!==1||!object(v.limits))throw Error('분석 설정 형식이 잘못되었습니다.');
   if(Object.keys(v.limits).length>50||Object.entries(v.limits).some(([k,n])=>!k.startsWith('domains.')||k.length>200||!Number.isFinite(n)))throw Error('숫자 상한 규칙은 최대 50개입니다.');
   const scopes={};
   if(v.coverage!=null){
     if(!object(v.coverage)||!object(v.coverage.scopes))throw Error('관측 범위 형식이 잘못되었습니다.');
     const names=Object.keys(v.coverage.scopes);
     if(names.length>50)throw Error('관측 범위는 최대 50개입니다.');
     for(const name of names){
       if(name.length>200||!/^[^/]+\/(?:MAKER|PUBLISHED)$/.test(name))throw Error('관측 범위 이름이 잘못되었습니다.');
       const row=v.coverage.scopes[name];
       if(!object(row)||!['METADATA','OPERATOR_CONFIRMED','UNKNOWN'].includes(row.coverageBasis))throw Error('관측 근거가 잘못되었습니다.');
       if(row.coverageBasis!=='UNKNOWN'&&!Number.isFinite(row.observationEndUtcMsExclusive))throw Error('관측 종료 시각이 잘못되었습니다.');
       scopes[name]={coverageBasis:row.coverageBasis,observationEndUtcMsExclusive:row.coverageBasis==='UNKNOWN'?null:row.observationEndUtcMsExclusive};
     }
   }
   return {kind:v.kind,schemaVersion:1,limits:{...v.limits},coverage:{scopes}};}
 function contentStats(reports){const groups=new Map(),seen=new Set();let unavailable=0,retained=0;
   for(const r of reports){const history=data(r,'RunHistory');if(!history){unavailable++;continue;}
     for(const [id,e]of entries(history.entries)){if(!object(e))continue;const key=r.worldId+'/'+r.environment+'/'+r.profileCode+'/'+(e.settlementId||id);if(seen.has(key))continue;seen.add(key);retained++;
       const groupKey=JSON.stringify([r.worldId,r.environment,e.dungeonId||'UNKNOWN',e.contentVersion||'UNKNOWN',e.balanceVersion||'UNKNOWN']);
       const g=groups.get(groupKey)||{worldId:r.worldId,environment:r.environment,dungeonId:e.dungeonId||'UNKNOWN',contentVersion:e.contentVersion||'UNKNOWN',balanceVersion:e.balanceVersion||'UNKNOWN',retainedSettlements:0,successes:0,escapes:0,failures:0,unknown:0,rewardGold:0,knownRewardRows:0};g.retainedSettlements++;
       if(e.settlementOutcome==='SUCCESS'||(!e.settlementOutcome&&e.winner==='PARTY'))g.successes++;
       else if(e.settlementOutcome==='EMERGENCY_ESCAPE')g.escapes++;
       else if(e.settlementOutcome||e.winner)g.failures++;else g.unknown++;
       if(Number.isFinite(e.summary?.gold)){g.rewardGold+=e.summary.gold;g.knownRewardRows++;}groups.set(groupKey,g);
     }}
   return {coverage:'계정에 보존된 정산 기록만 집계합니다. 오래된 기록 삭제·미수집 계정·진행 중 탐험은 포함하지 않습니다. 콘텐츠/밸런스 버전을 분리합니다.',unavailableAccounts:unavailable,retainedSettlements:retained,rows:[...groups.values()].map(g=>({...g,successRate:g.retainedSettlements>g.unknown?g.successes/(g.retainedSettlements-g.unknown):null}))};}
 function resolveCoverage(input,scopeFilter,rowScope){
   const viewed=object(input)&&Number.isFinite(input.viewedAtUtcMs)?input.viewedAtUtcMs:null;
   const unknown={observationEndUtcMsExclusive:null,coverageBasis:'UNKNOWN',viewedAtUtcMs:viewed};
   if(typeof input==='number'&&Number.isFinite(input)){
     if(!scopeFilter||scopeFilter!==rowScope)return {observationEndUtcMsExclusive:null,coverageBasis:'UNKNOWN',viewedAtUtcMs:null};
     return {observationEndUtcMsExclusive:input,coverageBasis:'OPERATOR_CONFIRMED',viewedAtUtcMs:null};
   }
   if(!object(input))return unknown;
   let entry=null;
   if(object(input.scopes)&&object(input.scopes[rowScope]))entry=input.scopes[rowScope];
   else if(scopeFilter&&scopeFilter===rowScope&&(input.coverageBasis||Number.isFinite(input.observationEndUtcMsExclusive)))entry=input;
   if(!entry)return unknown;
   if(!['METADATA','OPERATOR_CONFIRMED'].includes(entry.coverageBasis)||!Number.isFinite(entry.observationEndUtcMsExclusive))return unknown;
   return {observationEndUtcMsExclusive:entry.observationEndUtcMsExclusive,coverageBasis:entry.coverageBasis,viewedAtUtcMs:viewed};
 }
 function durableAnalysis(documents,scope,asOf){
   const input=asOf;
   const unique=new Map();for(const d of documents)if(['DE_ACCOUNT_JOURNAL','DE_ACCOUNT_ACTIVITY'].includes(d.kind)&&(!scope||scope===d.worldId+'/'+d.environment))unique.set([d.worldId,d.environment,d.kind,d.eventId].join('/'),d);
   const people=new Map(),daily=new Map(),economy=new Map(),transactions=[];
   for(const d of unique.values()){
     const world=d.worldId+'/'+d.environment;
     if(d.kind==='DE_ACCOUNT_JOURNAL')for(const change of Object.values(d.changes||{})){
       if(!Number.isFinite(change.delta))continue;
       transactions.push({scope:world,eventId:d.eventId,profileCode:d.profileCode,atUtcMs:d.atUtcMs,reason:d.reason,...change});
       const key=world+'/'+change.path,row=economy.get(key)||{scope:world,path:change.path,inflow:0,outflow:0,transactions:0};
       row.inflow+=Math.max(0,change.delta);row.outflow+=Math.max(0,-change.delta);row.transactions++;economy.set(key,row);
     }
     if(d.kind==='DE_ACCOUNT_ACTIVITY'&&Number.isInteger(d.dayUtc)&&d.dayUtc>=0&&d.dayUtc<100000000){
       const key=world+'/'+d.profileCode,row=people.get(key)||{scope:world,profileCode:d.profileCode,createdAtUtcMs:0,days:new Set()};
       row.days.add(d.dayUtc);if(Number.isFinite(d.createdAtUtcMs)&&d.createdAtUtcMs>0&&d.createdAtUtcMs<=d.dayUtc*86400000+86400000)row.createdAtUtcMs=d.createdAtUtcMs;people.set(key,row);
       const date=new Date(d.dayUtc*86400000).toISOString().slice(0,10),dk=world+'/'+date,set=daily.get(dk)||{scope:world,date,profiles:new Set()};set.profiles.add(d.profileCode);daily.set(dk,set);
     }
   }
   const cohorts=new Map(),activity=[],bases=new Set();
   const viewedAt=object(input)&&Number.isFinite(input.viewedAtUtcMs)?input.viewedAtUtcMs:null;
   for(const row of people.values()){
     const coverage=resolveCoverage(input,scope||'',row.scope);bases.add(coverage.coverageBasis);
     const days=[...row.days].sort((a,b)=>a-b),last=days.at(-1);let returns=0;
     for(let i=1;i<days.length;i++)if(days[i]-days[i-1]>=7)returns++;
     let inactiveToday=null,inactiveDaysBasis=null;
     if(typeof input==='number'&&Number.isFinite(input)){inactiveToday=Math.floor(input/86400000);inactiveDaysBasis='EXPLICIT_CLOCK';}
     else if(viewedAt!=null){inactiveToday=Math.floor(viewedAt/86400000);inactiveDaysBasis='VIEWED_AT';}
     activity.push({scope:row.scope,profileCode:row.profileCode,createdAtUtcMs:row.createdAtUtcMs||null,activeDays:days.length,lastActiveDayUtc:last,inactiveDays:inactiveToday==null?null:Math.max(0,inactiveToday-last),inactiveDaysBasis,returnsAfter7Days:returns,coverageBasis:coverage.coverageBasis});
     if(!row.createdAtUtcMs)continue;
     const first=Math.floor(row.createdAtUtcMs/86400000),key=row.scope+'/'+first,c=cohorts.get(key)||{scope:row.scope,createdDay:new Date(first*86400000).toISOString().slice(0,10),accounts:0,maturedD1:0,returnedD1:0,maturedD7:0,returnedD7:0,coverageBasis:coverage.coverageBasis,observationEndUtcMsExclusive:coverage.observationEndUtcMsExclusive};c.accounts++;
     c.coverageBasis=coverage.coverageBasis;c.observationEndUtcMsExclusive=coverage.observationEndUtcMsExclusive;
     for(const offset of [1,7]){
       const targetEnd=(first+offset+1)*86400000;
       if(coverage.coverageBasis!=='UNKNOWN'&&targetEnd<=coverage.observationEndUtcMsExclusive){c['maturedD'+offset]++;if(row.days.has(first+offset))c['returnedD'+offset]++;}
     }
     cohorts.set(key,c);
   }
   const basis=bases.size===1?[...bases][0]:(bases.size?'MIXED':'UNKNOWN');
   let observationEndUtcMsExclusive=null;
   if(typeof input==='number'&&Number.isFinite(input)&&scope)observationEndUtcMsExclusive=input;
   else if(scope&&object(input)&&object(input.scopes)&&object(input.scopes[scope])&&Number.isFinite(input.scopes[scope].observationEndUtcMsExclusive)&&input.scopes[scope].coverageBasis!=='UNKNOWN')observationEndUtcMsExclusive=input.scopes[scope].observationEndUtcMsExclusive;
   else if(scope&&object(input)&&Number.isFinite(input.observationEndUtcMsExclusive)&&input.coverageBasis&&input.coverageBasis!=='UNKNOWN')observationEndUtcMsExclusive=input.observationEndUtcMsExclusive;
   return {coverage:'영구 저장 후 수집된 거래·UTC 활동일 기록입니다. 리텐션 분모는 확인된 관측 종료만 사용합니다. 범위가 없으면 미산정이며 0%가 아닙니다. 열람 시각은 자료의 오래됨 안내에만 씁니다. 도입 전 가입일·활동과 저장 실패로 남지 않은 활동은 복원하지 않습니다.',coverageBasis:basis,observationEndUtcMsExclusive,viewedAtUtcMs:viewedAt,retentionStatus:basis==='UNKNOWN'||bases.has('UNKNOWN')?'COVERAGE_UNKNOWN':'OBSERVED',transactions,economy:[...economy.values()],activity,daily:[...daily.values()].map(({profiles,...r})=>({...r,activeAccounts:profiles.size})),cohorts:[...cohorts.values()].map(r=>({...r,retentionD1:r.maturedD1?r.returnedD1/r.maturedD1:null,retentionD7:r.maturedD7?r.returnedD7/r.maturedD7:null}))};
 }
 function presentDurable(documents,scope,storedContext,viewedAtUtcMs){
   const stored=object(storedContext)?storedContext:{};
   return durableAnalysis(documents,scope||'',{viewedAtUtcMs:Number.isFinite(viewedAtUtcMs)?viewedAtUtcMs:null,observationEndUtcMsExclusive:stored.observationEndUtcMsExclusive,coverageBasis:stored.coverageBasis,scopes:stored.scopes});
 }
 function durableCsv(result){
   const stamp={coverageBasis:result.coverageBasis,observationEndUtcMsExclusive:result.observationEndUtcMsExclusive,viewedAtUtcMs:result.viewedAtUtcMs,retentionStatus:result.retentionStatus};
   const withStamp=rows=>(rows||[]).map(row=>({...row,...stamp}));
   return {cohorts:csv(withStamp(result.cohorts)),activity:csv(withStamp(result.activity)),transactions:csv(withStamp(result.transactions))};
 }
 const api={Collection,parseDocuments,data,entries,flatten,valueAt,findings,summary,stats,compare,csv,usage,collectionRows,monitoring,targetCommands,validateSettings,contentStats,durableAnalysis,presentDurable,durableCsv};
 if(typeof module!=='undefined')module.exports=api;else root.LiveOpsAnalysis=api;
})(globalThis);
