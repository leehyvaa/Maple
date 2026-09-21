const {test}=require('node:test');
const assert=require('node:assert/strict');
const A=require('./analysis.js');
test('durable activity deduplicates, scopes and right-censors real signup cohorts',()=>{
 const base={kind:'DE_ACCOUNT_ACTIVITY',schemaVersion:1,worldId:'w',environment:'MAKER',profileCode:'p',createdAtUtcMs:10*86400000};
 const docs=[{...base,eventId:'p:10',dayUtc:10},{...base,eventId:'p:11',dayUtc:11},{...base,eventId:'p:17',dayUtc:17}];
 let d=A.durableAnalysis([...docs,...docs,{...base,profileCode:'old',eventId:'old:17',dayUtc:17,createdAtUtcMs:0}],'w/MAKER',18*86400000);
 assert.equal(d.activity.length,2);assert.equal(d.cohorts[0].accounts,1);assert.equal(d.cohorts[0].retentionD1,1);assert.equal(d.cohorts[0].retentionD7,1);
 assert.equal(A.durableAnalysis(docs,'w/PUBLISHED').activity.length,0);
 assert.equal(A.durableAnalysis(docs,'w/MAKER',17*86400000).cohorts[0].retentionD7,null);
});
test('durable transactions preserve all changes and reject conflicting IDs',()=>{
 const doc={kind:'DE_ACCOUNT_JOURNAL',schemaVersion:1,worldId:'w',environment:'MAKER',eventId:'txn',profileCode:'p',changes:Array.from({length:30},(_,i)=>({path:'Inventory.stackables.item'+i,delta:i%2?5:-2}))};
 const c=new A.Collection();c.ingest(doc);c.ingest(doc);assert.throws(()=>c.ingest({...doc,reason:'different'}));
 const d=A.durableAnalysis(c.other,'w/MAKER');assert.equal(d.transactions.length,30);assert.equal(d.economy.length,30);
});
test('monitoring preserves unknown signup and right-censors signup cohorts',()=>{
 const start=Date.parse('2026-09-01T00:00:00Z'),s={sampleId:'one',worldId:'w',environment:'MAKER',observedAtUtcMs:start+86400000,activeProfiles:{old:start,new:start},logins:{new:{firstAtUtcMs:start,lastAtUtcMs:start,count:1,createdAtUtcMs:start},old:{firstAtUtcMs:start,lastAtUtcMs:start,count:1,createdAtUtcMs:0}}};
 let m=A.monitoring([s,s],'w/MAKER');assert.equal(m.activity.length,2);assert.equal(m.cohorts[0].knownCreatedAccounts,1);assert.equal(m.cohorts[0].maturedD1,0);assert.equal(m.activity.find(r=>r.profileCode==='old').createdAtUtcMs,null);
 m=A.monitoring([s,{...s,sampleId:'two',observedAtUtcMs:start+3*86400000,logins:{},activeProfiles:{new:start+86400000}}],'w/MAKER');assert.equal(m.cohorts[0].maturedD1,1);assert.equal(m.cohorts[0].observedD1,1);assert.equal(m.cohorts[0].maturedD7,0);
});
test('monitoring deduplicates samples and cumulative costs, preserves latency unknowns',()=>{
 const s={sampleId:'one',worldId:'w',environment:'MAKER',observedAtUtcMs:100,groups:[{operation:'buy',code:'FAIL',failures:5,successes:0,latencyCount:1,latencyTotalMs:5000,latencyMaxMs:5000,latencyBuckets:[0,0,0,0,1,0],affectedProfiles:{p:1}}],storage:{instanceTokenKnown:true,instanceToken:1,generation:1,buckets:[{attempts:10}]}};
 const m=A.monitoring([s,s,{...s,sampleId:'two',observedAtUtcMs:200,groups:[],storage:{...s.storage,buckets:[{attempts:12}]}}],'w/MAKER');assert.equal(m.operations[0].failures,5);assert.equal(m.operations[0].meanMs,5000);assert.equal(m.operations[0].p95UpperBoundMs,10000);assert.equal(m.costs.length,1);assert.equal(m.costs[0].attempts,12);assert(m.alerts.some(r=>r.rule==='FAILURE_RATE'&&r.affectedProfiles[0]==='p'));
});
test('target extraction is fixed, grouped by twenty and rejects command injection or mixed scopes',()=>{
 const reports=Array.from({length:21},(_,i)=>{const r=report();r.profileCode='p'+i;r.domains.PlayerCore.data.ownerProfileCode=r.profileCode;return r;});const plan=A.targetCommands(reports,'template','case-1234');assert.equal(plan.targets.length,21);assert.equal(plan.commands.length,2);assert(plan.commands[0].startsWith('opsbulk prepare-profiles '));assert.throws(()=>A.targetCommands(reports,'mail\nopsrole','case-1234'));reports[0].environment='PUBLISHED';assert.throws(()=>A.targetCommands(reports,'template','case-1234'));
});
test('CSV keeps genuine negative numbers numeric while neutralizing untrusted strings',()=>{const text=A.csv([{n:-5,s:'-5',formula:'=1+1'}]);assert(text.includes('"-5","\'-5","\'=1+1"'));});
test('analysis settings validate every field and cannot smuggle executable values',()=>{assert.deepEqual(A.validateSettings({kind:'DE_ANALYSIS_SETTINGS',schemaVersion:1,limits:{'domains.Resources.data.gold':100}}).limits,{'domains.Resources.data.gold':100});assert.throws(()=>A.validateSettings({kind:'DE_ANALYSIS_SETTINGS',schemaVersion:1,limits:{x:'alert(1)'}}));});
test('failure alert denominator includes successful responses of the same operation',()=>{const s={sampleId:'s',groups:[{operation:'buy',code:'FAIL',failures:5},{operation:'buy',code:'OK',successes:1000}]};assert(!A.monitoring([s]).alerts.some(r=>r.rule==='FAILURE_RATE'));});
function report(){return {kind:'DE_ACCOUNT_EXPORT',schemaVersion:1,exportId:'test-1',profileCode:'sample',worldId:'test-world',environment:'MAKER',observedAtUtcMs:1000,complete:false,domains:{PlayerCore:{status:'READABLE',data:{schemaVersion:2,ownerProfileCode:'sample',expeditionName:'한글 탐험대'}},Resources:{status:'READABLE',data:{gold:100,wallet:{schemaVersion:1,crystal:5}}}}};}
test('content results use retained settlement IDs, separate versions and preserve unknown outcomes',()=>{const r=report();r.domains.RunHistory={status:'READABLE',data:{entries:{one:{settlementId:'one',dungeonId:'d',contentVersion:'1',balanceVersion:'1',settlementOutcome:'SUCCESS',summary:{gold:10}},two:{settlementId:'two',dungeonId:'d',contentVersion:'1',balanceVersion:'1'},three:{settlementId:'three',dungeonId:'d',contentVersion:'1',balanceVersion:'2',settlementOutcome:'EMERGENCY_ESCAPE'}}}};const c=A.contentStats([r,r]);assert.equal(c.retainedSettlements,3);assert.equal(c.rows.length,2);assert.equal(c.rows[0].unknown,1);assert.equal(c.rows[0].successRate,1);assert.equal(c.rows[0].rewardGold,10);});
test('UTF-8 split parts restore exactly, out of order and duplicates are idempotent',()=>{const c=new A.Collection(),r=report(),hex=Buffer.from(JSON.stringify(r)).toString('hex');const parts=[];for(let i=0;i<hex.length;i+=14)parts.push(hex.slice(i,i+14));parts.map((data,i)=>({kind:'DE_ACCOUNT_EXPORT_PART',schemaVersion:1,exportId:r.exportId,page:i+1,total:parts.length,encoding:'UTF8_HEX',data})).reverse().forEach(p=>{c.ingest(p);c.ingest(p);});assert.deepEqual(c.latest()[0],r);assert.equal(c.incomplete().length,0);});
test('partial and conflicting parts cannot silently masquerade as complete',()=>{const c=new A.Collection(),p={kind:'DE_ACCOUNT_EXPORT_PART',schemaVersion:1,exportId:'x',page:1,total:2,encoding:'UTF8_HEX',data:'7b'};c.ingest(p);assert.equal(c.incomplete().length,1);assert.equal(c.exports.size,0);assert.throws(()=>c.ingest({...p,data:'7d'}));assert.throws(()=>c.ingest({...p,page:3}));});
test('adjacent formatted JSON and braces inside quoted data parse',()=>{const r=report();r.domains.PlayerCore.data.expeditionName='} [ " <script>';assert.deepEqual(A.parseDocuments(JSON.stringify(r,null,2)+'\n'+JSON.stringify(r)),[r,r]);assert.throws(()=>A.parseDocuments('{"x":'));assert.throws(()=>A.parseDocuments('javascript:alert(1)'));});
test('unknown is not zero, environment scope and numeric stats are explicit',()=>{const a=report(),b=report();b.exportId='test-2';b.profileCode='other';b.domains.Resources.status='MISSING';assert.equal(A.summary(b).gold,null);const s=A.stats([a,b],'domains.Resources.data.gold');/* raw fields are explicitly selected; absent payload is unknown */delete b.domains.Resources.data;const t=A.stats([a,b],'domains.Resources.data.gold');assert.equal(t.numericCount,1);assert.equal(t.unavailable,1);assert.equal(t.mean,100);b.environment='PUBLISHED';assert.throws(()=>A.compare(a,b));});
test('bounded rules distinguish invalid counts from threshold review',()=>{const r=report();r.domains.Resources.data.gold=-1;const f=A.findings(r,{'domains.Resources.data.wallet.crystal':4});assert(f.some(x=>x.rule==='INVALID_COUNT'&&x.severity==='오류'));assert(f.some(x=>x.rule==='CUSTOM_THRESHOLD'&&x.severity==='확인 필요'));assert(f.some(x=>x.rule==='DOMAIN_UNAVAILABLE'));});
test('CSV blocks spreadsheet formulas and JSON prototype keys remain inert',()=>{assert(A.csv([{name:'=HYPERLINK("x")',n:-5}]).includes("'=HYPERLINK"));const flat=A.flatten(JSON.parse('{"__proto__":{"polluted":true}}'));assert.equal({}.polluted,undefined);assert.equal(flat['__proto__.polluted'],true);});
test('bundle reload preserves multiple observations and chooses latest',()=>{const c=new A.Collection(),a=report(),b=report();b.exportId='later';b.observedAtUtcMs=2000;b.domains.Resources.data.gold=130;c.ingest(a);c.ingest(b);const d=new A.Collection();d.ingest({kind:'DE_LIVEOPS_BUNDLE',schemaVersion:1,documents:c.documents()});assert.equal(d.exports.size,2);assert.equal(d.latest()[0].exportId,'later');assert(A.compare(a,b).some(r=>r.field==='Resources.data.gold'&&r.delta===30));});
test('health-only imports retain separate environment scopes and deduplicate samples',()=>{const c=new A.Collection();const a={kind:'DE_LIVEOPS_HEALTH',sampleId:'a',worldId:'world',environment:'MAKER',activeProfiles:{p:86400000},groups:[{operation:'buy',code:'OK',successes:2,failures:0}]};c.ingest(a);c.ingest(a);c.ingest({...a,sampleId:'b',environment:'PUBLISHED'});assert.deepEqual(c.scopes(),['world/MAKER','world/PUBLISHED']);assert.equal(A.usage([...c.samples.values()],'world/MAKER').operations[0].successes,2);});
test('missing squad references are review hints and retired preset references are ignored',()=>{const r=report();r.domains.Characters={status:'READABLE',data:{characters:[{characterId:'live',level:1}]}};r.domains.Squads={status:'READABLE',data:{activeSquadId:'s1',squads:[{squadId:'s1',memberIds:['missing']}],dispatchPresets:{old:['retired']}}};const f=A.findings(r);assert.equal(f.filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,1);assert.equal(f.find(x=>x.rule==='SQUAD_MEMBER_MISSING').detail.startsWith('missing '),true);assert(!f.some(x=>x.rule==='ACTIVE_SQUAD_MISSING'));assert(!f.some(x=>String(x.detail).includes('retired')));assert.equal(f.find(x=>x.rule==='SQUAD_MEMBER_MISSING').severity,'확인 필요');});
function readableReport(characters,memberIds){const r=report();for(const key of ['ActiveRun','Resources','Inventory','PendingJobs','RunHistory','QuestProgress','AchievementProgress','GeneralMail','GameplayFactOutbox','League'])r.domains[key]={status:'READABLE',data:{}};r.domains.PlayerCore.data.ownerProfileCode=r.profileCode;r.domains.Characters={status:'READABLE',data:{characters}};r.domains.Squads={status:'READABLE',data:{activeSquadId:'s1',squads:[{squadId:'s1',memberIds}],dispatchPresets:{old:['retired']}}};return r;}
function connected(report){const text=JSON.stringify(report);const collection=new A.Collection();for(const doc of A.parseDocuments(text))collection.ingest(doc);const source=collection.latest();const rows=source.map(r=>({...A.summary(r),record:r}));const flagged=rows.filter(r=>r.findings>0);const flags=flagged.flatMap(r=>A.findings(r.record));return {summary:A.summary(source[0]),findings:A.findings(source[0]),flags,csv:A.csv(flags)};}
test('array rosters count characterId and keep summary, filter and csv aligned',()=>{const present=readableReport([{characterId:'a',level:1},{characterId:'market-9',level:2},{characterId:'c',level:1}],['c','a','market-9']);const reordered=readableReport([{characterId:'c',level:1},{characterId:'a',level:1},{characterId:'market-9',level:2}],['a','market-9','c']);const connectedPresent=connected(present);const connectedReordered=connected(reordered);assert.equal(connectedPresent.findings.filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,0);assert.equal(connectedPresent.summary.findings,0);assert.equal(connectedPresent.flags.length,0);assert.equal(connectedPresent.csv.includes('SQUAD_MEMBER_MISSING'),false);assert.deepEqual(connectedPresent.findings,connectedReordered.findings);const removed=readableReport([{characterId:'a',level:1},{characterId:'market-9',level:2}],['a','market-9','c']);const connectedRemoved=connected(removed);const missing=connectedRemoved.findings.filter(x=>x.rule==='SQUAD_MEMBER_MISSING');assert.equal(missing.length,1);assert.equal(missing[0].detail.startsWith('c '),true);assert.equal(connectedRemoved.summary.findings,connectedRemoved.findings.filter(x=>x.severity!=='안내').length);assert.equal(connectedRemoved.flags.filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,1);assert.equal(connectedRemoved.csv.includes('c / 재조회로 관측 시차를 확인하세요.'),true);const indexLike=readableReport([{characterId:'hero',level:1}],['0']);assert.equal(A.findings(indexLike).filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,1);const keyed=readableReport({live:{level:1}},['live']);assert.equal(A.findings(keyed).filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,1);});
test('unreadable character domains and other diagnostics stay unchanged',()=>{const r=readableReport([{characterId:'a',level:0}],['a']);r.domains.Resources.data.gold=-1;r.domains.PlayerCore.data.ownerProfileCode='other';const f=A.findings(r);assert(f.some(x=>x.rule==='INVALID_LEVEL'));assert(f.some(x=>x.rule==='INVALID_COUNT'));assert(f.some(x=>x.rule==='OWNER_MISMATCH'));assert.equal(f.filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,0);r.domains.Characters={status:'MISSING'};assert.equal(A.findings(r).filter(x=>x.rule==='SQUAD_MEMBER_MISSING').length,0);assert(A.findings(r).some(x=>x.rule==='DOMAIN_UNAVAILABLE'&&x.path==='Characters'));});
test('saving incomplete imports preserves every received part',()=>{const c=new A.Collection();c.ingest({kind:'DE_ACCOUNT_EXPORT_PART',schemaVersion:1,exportId:'partial',page:2,total:3,encoding:'UTF8_HEX',data:'7b'});const next=new A.Collection();next.ingest({kind:'DE_LIVEOPS_BUNDLE',schemaVersion:1,documents:c.documents()});assert.deepEqual(next.incomplete(),c.incomplete());});
test('archived retention ignores the PC clock until coverage is confirmed',()=>{
 const fs=require('node:fs');
 const path=require('node:path');
 const day=86400000, born=Date.parse('2026-09-01T12:00:00Z'), first=Math.floor(born/day);
 const docs=[0,1].map(offset=>({kind:'DE_ACCOUNT_ACTIVITY',schemaVersion:1,worldId:'review-world',environment:'MAKER',profileCode:'review-profile',eventId:'review-profile:'+(first+offset),dayUtc:first+offset,atUtcMs:(first+offset)*day,createdAtUtcMs:born}));
 const other={...docs[0],worldId:'other-world',environment:'PUBLISHED',profileCode:'other-profile',eventId:'other:0'};
 const realNow=Date.now;
 try {
  Date.now=()=>Date.parse('2026-09-03T00:00:00Z');
  const early=A.durableAnalysis(docs,'review-world/MAKER');
  Date.now=()=>Date.parse('2026-09-22T00:00:00Z');
  const late=A.durableAnalysis(docs,'review-world/MAKER');
  assert.equal(early.cohorts[0].maturedD7,0);assert.equal(late.cohorts[0].maturedD7,0);
  assert.equal(early.cohorts[0].retentionD7,null);assert.equal(late.cohorts[0].retentionD7,null);
  assert.equal(early.retentionStatus,'COVERAGE_UNKNOWN');assert.equal(late.activity[0].inactiveDays,null);
  assert.equal(early.cohorts[0].returnedD7,late.cohorts[0].returnedD7);
 } finally { Date.now=realNow; }
 const short=Date.parse('2026-09-03T00:00:00Z');
 const closed=(first+8)*day;
 const returned=[...docs,{...docs[0],eventId:'review-profile:'+(first+7),dayUtc:first+7,atUtcMs:(first+7)*day}];
 const unknownView=A.presentDurable(docs,'review-world/MAKER',{scopes:{}},Date.parse('2026-09-22T00:00:00Z'));
 assert.equal(unknownView.cohorts[0].retentionD7,null);assert.equal(unknownView.viewedAtUtcMs,Date.parse('2026-09-22T00:00:00Z'));
 const tooEarly=A.presentDurable(docs,'review-world/MAKER',{scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:short}}},Date.parse('2026-09-22T00:00:00Z'));
 assert.equal(tooEarly.cohorts[0].maturedD7,0);assert.equal(tooEarly.cohorts[0].retentionD7,null);
 const absent=A.presentDurable(docs,'review-world/MAKER',{scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:closed}}},short);
 assert.equal(absent.cohorts[0].maturedD7,1);assert.equal(absent.cohorts[0].returnedD7,0);assert.equal(absent.cohorts[0].retentionD7,0);
 const back=A.presentDurable(returned,'review-world/MAKER',{scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:closed}}},short);
 assert.equal(back.cohorts[0].maturedD7,1);assert.equal(back.cohorts[0].returnedD7,1);assert.equal(back.cohorts[0].retentionD7,1);
 assert.equal(A.presentDurable(docs,'review-world/MAKER',{scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:closed-1}}},short).cohorts[0].maturedD7,0);
 assert.equal(A.presentDurable(docs,'review-world/MAKER',{scopes:{'review-world/MAKER':{coverageBasis:'METADATA',observationEndUtcMsExclusive:closed}}},short).cohorts[0].retentionD7,0);
 const mixed=A.durableAnalysis([docs[0],other],'',{scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:closed}}});
 assert.equal(mixed.cohorts.find(row=>row.scope==='review-world/MAKER').coverageBasis,'OPERATOR_CONFIRMED');
 assert.equal(mixed.cohorts.find(row=>row.scope==='other-world/PUBLISHED').coverageBasis,'UNKNOWN');
 assert.equal(mixed.cohorts.find(row=>row.scope==='other-world/PUBLISHED').maturedD7,0);
 const saved=new A.Collection();docs.forEach(doc=>saved.ingest(doc));
 saved.analysisContext={scopes:{'review-world/MAKER':{coverageBasis:'OPERATOR_CONFIRMED',observationEndUtcMsExclusive:short}}};
 const bundle={kind:'DE_LIVEOPS_BUNDLE',schemaVersion:1,documents:saved.documents(),analysisContext:saved.analysisContext};
 const reopened=new A.Collection();reopened.ingest(bundle);
 const firstView=A.presentDurable(reopened.other,'review-world/MAKER',reopened.analysisContext,short);
 const secondView=A.presentDurable(reopened.other,'review-world/MAKER',reopened.analysisContext,Date.parse('2026-09-22T00:00:00Z'));
 assert.equal(firstView.cohorts[0].maturedD7,secondView.cohorts[0].maturedD7);assert.equal(secondView.cohorts[0].retentionD7,null);
 assert.notEqual(firstView.viewedAtUtcMs,secondView.viewedAtUtcMs);
 const csv=A.durableCsv(secondView);assert.match(csv.cohorts,/OPERATOR_CONFIRMED/);assert.match(csv.cohorts,/COVERAGE_UNKNOWN|retentionStatus/);
 const app=fs.readFileSync(path.join(__dirname,'app.js'),'utf8');
 const source=fs.readFileSync(path.join(__dirname,'analysis.js'),'utf8');
 assert.match(app,/presentDurable\(localDurable\.other, scope, stored, viewedAtUtcMs\)/);
 assert.doesNotMatch(source,/Date\.now\s*\(/);
 assert.doesNotMatch(app,/durableAnalysis\s*\(/);
});
