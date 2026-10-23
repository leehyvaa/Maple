"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const gate = require("../../live_resilience_gate.cjs");

test("CSV scanner preserves composite IDs, quoted commas and embedded newlines", () => {
  const raw = 'codecId,aliasOrder,text\r\nX,1,"a,b"\r\nX,2,"a\n""quoted"""\r\n';
  assert.equal(gate.parseCsv(raw).rows[1].text, 'a\n"quoted"');
  const changed = raw.replace('"a,b"', '"different"');
  const risks = gate.catalogRisks("PersistenceCodecAliasData.csv", raw, changed, "codecId,aliasOrder");
  assert.deepEqual(risks.map(row => row.code), ["PERSISTED_ALIAS_DICTIONARY_CHANGED"]);
});
test("removed IDs, numeric limit reductions and schema changes fail closed", () => {
  const before = 'domainKey,maxBytes,schemaVersion\nA,100,1\nB,200,1\n';
  const after = 'domainKey,maxBytes,schemaVersion\nA,90,2\n';
  const codes = gate.catalogRisks("PersistenceDomainData.csv", before, after).map(row => row.code);
  assert(codes.includes("CATALOG_ID_REMOVED"));
  assert(codes.includes("CATALOG_LIMIT_REDUCED"));
  assert(codes.includes("SCHEMA_INCREASE_REQUIRES_MIGRATOR"));
  const rule = gate.catalogRisks("Rules.csv", 'ruleId,value\nMAX_COUNT,100\n', 'ruleId,value\nMAX_COUNT,10\n');
  assert.equal(rule[0].code, "CATALOG_RULE_LIMIT_REDUCED");
});
test("unclosed CSV and removed primary key cannot be treated as no risk", () => {
  assert.throws(() => gate.parseCsv('id,text\na,"unterminated'), /CSV_UNCLOSED_QUOTE/);
  assert.equal(gate.catalogRisks("A.csv", 'id,x\na,1\n', 'other,x\na,1\n')[0].code, "CATALOG_KEY_REMOVED");
});
test("all 77 row identities and executable bindings are mandatory", () => {
  const result = gate.checkRows({ rows: [{ row: 1, caseIds: [] }, { row: 1 }] }, new Map());
  assert(result.issues.some(row => row.code === "CLASSIFICATION_ROW_INVALID"));
  assert(result.issues.some(row => row.code === "CLASSIFICATION_CASE_NOT_IMPLEMENTED"));
  assert.equal(result.issues.filter(row => row.code === "CLASSIFICATION_ROW_MISSING").length, 76);
});

test("a broad scenario cannot pass when its supplemental actual cases fail or are not run", () => {
  for (const state of ['FAIL', 'NOT_RUN']) {
    const rows = [{id:'C_CATALOG',status:'PASS'},{id:'CATALOG_COLD',status:state}];
    gate.applySupplementalCases([{id:'C_CATALOG',supplementalCasePrefixes:['CATALOG_']}],rows,[]);
    assert.equal(rows[0].status,state);
    assert.deepEqual(rows[0].supplementalFailures,['CATALOG_COLD']);
  }
  const rows=[{id:'C_CATALOG',status:'PASS'}],issues=[];
  gate.applySupplementalCases([{id:'C_CATALOG',supplementalCasePrefixes:['CATALOG_']}],rows,issues);
  assert.equal(rows[0].status,'FAIL');
  assert.equal(issues[0].code,'SUPPLEMENTAL_CASE_GROUP_MISSING');
});
test("live base is explicit and scan-only is never an executing mode", () => {
  assert.throws(() => gate.parseArgs([]), /live-base/);
  assert.throws(() => gate.parseArgs(['--live-base', 'a23a64a6', '--live-base', 'HEAD']), /Duplicate/);
  assert.deepEqual(gate.parseArgs(['--live-base', 'a23a64a6', '--scan-only']), { base: 'a23a64a6', execute: false });
});
test("generated source locations and invalid canonical inputs fail the source gate", () => {
  const calls=[];
  const result=gate.checkGeneratedArtifacts('synthetic-root',(command,args,options)=>{
    calls.push({command,args,options});
    return {status:args[0].includes('source_map')?1:0,stdout:'',stderr:'stale'};
  });
  assert.deepEqual(result.map(row=>row.status),['FAIL','PASS']);
  assert(calls.every(row=>row.args.at(-1)==='--check'&&row.options.cwd==='synthetic-root'));
  assert(calls.every(row=>!row.args.includes('--publish')));
});

test("canonical input checks retain exact declarations and reject fallback artifacts", () => {
  const { checkManifest } = require('../../check_catalog_inputs.cjs');
  const manifest = { headers: ['dataSetName'], rows: [
    { dataSetName: 'DataSetManifestData', minRows: '2', cardinalityMode: 'MINIMUM', primaryKey: 'dataSetName' },
    { dataSetName: 'Current', minRows: '1', cardinalityMode: 'EXACT', primaryKey: 'id' },
  ] };
  const tables = new Map([['DataSetManifestData', manifest], ['Current', { headers: ['id'], rows: [{ id: 'kept' }] }]]);
  const names = new Set(['DataSetManifestData', 'Current']);
  assert.deepEqual(checkManifest(tables, names), []);
  manifest.rows[0].cardinalityMode = 'EXACT';
  assert(checkManifest(tables, names).some(x => x.code === 'SELF_CARDINALITY_INVALID'));
  manifest.rows[0].cardinalityMode = 'MINIMUM';
  manifest.rows[0].minRows = '1';
  assert(checkManifest(tables, names).some(x => x.code === 'SELF_CARDINALITY_INVALID'));
  manifest.rows[0].minRows = '2';
  tables.get('Current').rows.push({ id: 'kept' });
  const errors = checkManifest(tables, names);
  assert(errors.some(x => x.code === 'ROW_COUNT_INVALID') && errors.some(x => x.code === 'PRIMARY_KEY_INVALID'));
  tables.get('Current').rows.pop();
  names.add('RLS_Current');
  assert(checkManifest(tables, names).some(x => x.code === 'NATIVE_DATASET_UNDECLARED'));
});
test("canonical wire dictionary changes fail deployment even when immutable runtime readers remain usable", () => {
  const { checkCodecAliases } = require('../../check_catalog_inputs.cjs');
  const { readCsv } = require('../../builders/dataset_generation_support.cjs');
  const root = path.resolve(__dirname, '../../../..');
  const original = readCsv(path.join(root, 'RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv'));
  const { fingerprints } = JSON.parse(fs.readFileSync(path.join(root, 'tools/msw/fixtures/resilience/released_alias_faults.json')));
  assert.deepEqual(checkCodecAliases(original, fingerprints), []);
  const mutations = [
    rows => { [rows[0].propertyName, rows[1].propertyName] = [rows[1].propertyName, rows[0].propertyName]; },
    rows => { rows[1].propertyName = rows[0].propertyName; },
    rows => { rows[1].aliasOrder = rows[0].aliasOrder; },
    rows => { rows.splice(0, 1); },
    rows => { rows[0].propertyName = 'reusedForDifferentMeaning'; },
    rows => { rows[0].enabled = 'false'; },
    rows => { rows.push({ ...rows[0], aliasOrder: '9999', propertyName: 'newField' }); },
    rows => { rows[0].codecId = 'UNRELEASED_CODEC'; },
  ];
  for (const mutate of mutations) {
    const candidate = structuredClone(original); mutate(candidate.rows);
    assert(checkCodecAliases(candidate, fingerprints).length > 0, mutate.toString());
  }
  assert(checkCodecAliases(undefined, fingerprints).some(x => x.code === 'CODEC_ALIAS_TABLE_MISSING'));
});
test("RPC, direct timer, native callback and UoW sites are found and stale evidence fails", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-handler-gate-"));
  try {
    const folder = path.join(root, "RootDesk/MyDesk/Testing"); fs.mkdirSync(folder, { recursive: true });
    fs.writeFileSync(path.join(folder, "Example.mlua"), '@Logic\nscript Example extends Logic\n\t@ExecSpace("Server")\n\tmethod void RequestThing()\n\t\t_PersistenceUnitOfWorkLogic:Commit(unit, {reason="THING"})\n\tend\n\t@ExecSpace("ServerOnly")\n\tmethod void StartTimer()\n\t\t_TimerService:SetTimerRepeat(function() self:Tick() end, 1)\n\tend\n\t@ExecSpace("ServerOnly")\n\t@EventSender("Service", "UserService")\n\thandler HandleUserLeaveEvent(UserLeaveEvent event)\n\t\tself:Flush()\n\tend\nend\n');
    const rows = gate.scanEntries(root);
    assert.equal(rows.length, 3);
    assert.deepEqual(rows[0].entryKind, ['rpc', 'business_write']);
    assert(rows[1].entryKind.includes('timer_registration'));
    assert(rows[2].entryKind.includes('native_callback'));
    const old = structuredClone(rows); old[0].sourceEvidence.methodSha256 = "stale";
    const result = gate.checkCoverage(root, { entries: old }, new Map());
    assert(result.issues.some(row => row.code === "HANDLER_EVIDENCE_STALE"));
    assert.equal(result.issues.filter(row => row.code === "HANDLER_TESTS_MISSING").length, 3);
    assert(result.issues.some(row => row.code === "HANDLER_PHASE_UNMAPPED"));
  } finally {
    const resolved = path.resolve(root);
    assert(path.dirname(resolved) === path.resolve(os.tmpdir()));
    assert(path.basename(resolved).startsWith("de-handler-gate-"));
    fs.rmSync(resolved, { recursive: true, force: true });
  }
});

test("handler flag, rollback and credit evidence cannot pass with empty or unrelated claims", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-handler-policy-"));
  try {
    const folder = path.join(root, "RootDesk/MyDesk/Testing"); fs.mkdirSync(folder, { recursive: true });
    fs.writeFileSync(path.join(folder, "Example.mlua"), '@Logic\nscript Example extends Logic\n\t@ExecSpace("Server")\n\tmethod void RequestThing()\n\t\treturn\n\tend\nend\n');
    const row = gate.scanEntries(root)[0];
    const proof = {id:'READ_ONLY', test:{file:'tools/msw/tests/resilience/proof.py'}, coverage:{handlers:[row.id], phases:gate.STAGES}};
    Object.assign(row, { participants:'No mutable domains', physicalKeyPolicy:'No storage access', storageMode:'NONE', receiptPolicy:'No grant or debit',
      stageCases:Object.fromEntries(gate.STAGES.map(phase=>[phase,{notApplicable:true,reason:'Actual endpoint asserts native IO is unreachable',evidenceCase:proof.id}])),
      flagCases:[proof.id], rollbackCases:{notApplicable:true,reason:'Endpoint writes no stored bytes',evidenceCase:proof.id}, creditCase:proof.id, testIds:[proof.id] });
    const scenarios = new Map([[proof.id, proof]]);
    const check = value => gate.checkCoverage(root,{entries:[value]},scenarios).issues;
    assert.deepEqual(check(row), []);
    for (const field of ['flagCases','rollbackCases','creditCase']) {
      for (const invalid of [[],{},'UNREVIEWED',{status:'NOT_RUN'}]) {
        const changed = structuredClone(row); changed[field]=invalid;
        assert(check(changed).length > 0, field + ' accepted ' + JSON.stringify(invalid));
      }
      const missing = structuredClone(row); missing[field]=field==='creditCase'?'MISSING':['MISSING'];
      assert(check(missing).some(x=>x.code==='HANDLER_POLICY_CASE_INVALID'&&x.field===field));
    }
    proof.coverage.handlers=['another#Handler'];
    assert(check(row).some(x=>x.code==='HANDLER_POLICY_CASE_INVALID'));
    proof.coverage.handlers=[row.id]; delete proof.test;
    assert(check(row).some(x=>x.code==='HANDLER_POLICY_CASE_INVALID'));
    const noReason=structuredClone(row);noReason.rollbackCases={notApplicable:true,evidenceCase:proof.id};
    assert(check(noReason).some(x=>x.code==='UNPROVEN_POLICY_NOT_APPLICABLE'));
  } finally {
    const resolved = path.resolve(root);
    assert(path.dirname(resolved) === path.resolve(os.tmpdir()));
    assert(path.basename(resolved).startsWith("de-handler-policy-"));
    fs.rmSync(resolved, { recursive: true, force: true });
  }
});

test("six release scope is exactly six criteria and 192 Server RPCs, preserving extended cases", () => {
  const root=path.resolve(__dirname,'../../../..');
  const manifest=JSON.parse(fs.readFileSync(path.join(root,'tools/msw/fixtures/resilience/scenarios.json'),'utf8'));
  assert(gate.validSixContract(manifest.sixCriteriaRelease));
  assert.equal(manifest.cases.length,1416);
  assert.equal(manifest.sixCriteriaRelease.criteria[2].tests.length,8);
  assert.equal(manifest.sixCriteriaRelease.criteria[3].tests.length,3);
  const changed=structuredClone(manifest.sixCriteriaRelease); changed.expectedServerRpcCount=193;
  assert.equal(gate.validSixContract(changed),false);
  changed.expectedServerRpcCount=192; changed.criteria[5].tests=[{file:'invented.py'}];
  assert.equal(gate.validSixContract(changed),false);
});

test("runtime evidence requires exact candidate, live base, source and real hashed artifacts", () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'de-six-runtime-'));
  try {
    const log=path.join(root,'maker.log'); fs.writeFileSync(log,'Actual local test evidence fixture');
    const evidence=[{path:log,sha256:gate.sha(fs.readFileSync(log))}];
    const context={candidate:'c'.repeat(40),base:'b'.repeat(40),sourceSha256:'a'.repeat(64),productClean:true};
    const runtime={environment:'MAKER',candidate:context.candidate,liveBase:context.base,sourceSha256:context.sourceSha256,
      build:{errorCount:0,evidence},flows:Object.fromEntries(['LOGIN','DISPATCH','SETTLEMENT','SHOP','MARKET'].map(x=>[x,{status:'PASS',evidence}]))};
    assert.equal(gate.makerFlowStatus(runtime,context),'PASS');
    assert.equal(gate.makerRollbackStatus(runtime,context),'NOT_RUN');
    runtime.rollback={base:context.base,status:'PASS',evidence};
    assert.equal(gate.makerRollbackStatus(runtime,context),'PASS');
    runtime.rollback.base='a23';assert.equal(gate.makerRollbackStatus(runtime,context),'NOT_RUN');
    runtime.rollback.base=context.base;runtime.rollback.evidence=[];assert.equal(gate.makerRollbackStatus(runtime,context),'NOT_RUN');
    for (const field of ['candidate','liveBase','sourceSha256','environment']) {
      const changed=structuredClone(runtime);changed[field]='old';assert.equal(gate.makerFlowStatus(changed,context),'NOT_RUN');
    }
    assert.equal(gate.makerFlowStatus(runtime,{...context,productClean:false}),'NOT_RUN');
    runtime.flows.MARKET.evidence=[{path:log,sha256:'0'.repeat(64)}];
    assert.equal(gate.makerFlowStatus(runtime,context),'NOT_RUN');
    runtime.flows.MARKET.evidence=evidence;fs.writeFileSync(log,'changed');
    assert.equal(gate.makerFlowStatus(runtime,context),'NOT_RUN');
  } finally { assert.equal(path.dirname(path.resolve(root)),path.resolve(os.tmpdir()));fs.rmSync(root,{recursive:true,force:true}); }
});

test("native credits require same base workload duration and strictly lower actual Get and Set totals", () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'de-six-credits-'));
  try {
    const log=path.join(root,'credits.log');fs.writeFileSync(log,'native total fixture');
    const evidence=[{path:log,sha256:gate.sha(fs.readFileSync(log))}];
    const context={candidate:'c'.repeat(40),base:'b'.repeat(40),sourceSha256:'a'.repeat(64),productClean:true};
    const reading={scenario:'C11',durationSeconds:1200,workloadSha256:'d'.repeat(64),getCredits:100,setCredits:100,evidence};
    const runtime={environment:'MAKER',candidate:context.candidate,liveBase:context.base,sourceSha256:context.sourceSha256,
      credits:{measurementKind:'NATIVE_CREDIT_TOTALS',scenario:'C11',before:{...reading,base:context.base},after:{...reading,candidate:context.candidate,getCredits:90,setCredits:90}}};
    assert.equal(gate.matchedCreditStatus(runtime,context),'PASS');
    for (const change of [r=>r.credits.before.base='a23',r=>r.credits.after.candidate='old',r=>r.credits.after.durationSeconds=1199,
      r=>r.credits.after.workloadSha256='e'.repeat(64),r=>r.credits.measurementKind='MODEL',r=>r.credits.before.evidence=[]]) {
      const r=structuredClone(runtime);change(r);assert.equal(gate.matchedCreditStatus(r,context),'NOT_RUN');
    }
    for (const key of ['getCredits','setCredits']) { const r=structuredClone(runtime);r.credits.after[key]=100;assert.equal(gate.matchedCreditStatus(r,context),'FAIL'); }
    assert.equal(gate.matchedCreditStatus(null,context),'NOT_RUN');
  } finally { assert.equal(path.dirname(path.resolve(root)),path.resolve(os.tmpdir()));fs.rmSync(root,{recursive:true,force:true}); }
});

test("saved unittest imports reject old candidate, wrong base, changed test, skipped and unproven subset", () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'de-six-import-'));
  try {
    fs.mkdirSync(path.join(root,'tests'));const file='tests/check.py';fs.writeFileSync(path.join(root,file),'# fixture');
    const log=path.join(root,'run.log');fs.writeFileSync(log,'test_one (fixture.Check.test_one) ... ok\nRan 1 test in 0.1s\n\nOK\n');
    const exec=require('node:child_process').execFileSync;
    const git=args=>exec('git',args,{cwd:root,encoding:'utf8',windowsHide:true}).trim();
    git(['init','--quiet']);git(['add','tests/check.py']);git(['-c','user.name=Gate fixture','-c','user.email=gate@example.invalid','commit','--quiet','-m','fixture']);
    const candidate=git(['rev-parse','HEAD']);
    const context={candidate,base:candidate,sourceSha256:'a'.repeat(64),productClean:true};
    const test={file,method:'Check.test_one'};
    const proof={test,sourceHead:context.candidate,candidate:context.candidate,liveBase:context.base,sourceSha256:context.sourceSha256,
      status:'PASS',exitCode:0,executedCases:1,skippedCases:0,testSha256:gate.sha(fs.readFileSync(path.join(root,file))),logs:[{path:log,sha256:gate.sha(fs.readFileSync(log))}]};
    assert(gate.verifySavedExecution(root,test,proof,context));
    for (const change of [p=>p.sourceHead='3e81a022',p=>p.candidate='old',p=>p.liveBase='a23',p=>p.sourceSha256='old',p=>p.skippedCases=1,
      p=>p.executedCases=2,p=>p.testSha256='old',p=>p.logs[0].sha256='old',p=>p.status='PASS_REUSED']) {
      const p=structuredClone(proof);change(p);assert.equal(gate.verifySavedExecution(root,test,p,context),false);
    }
    assert.equal(gate.verifySavedExecution(root,{file,method:null},proof,context),false);
    assert.equal(gate.verifySavedExecution(root,test,proof,{...context,productClean:false}),false);
    fs.writeFileSync(path.join(root,'notes.md'),'documentation only');git(['add','notes.md']);git(['-c','user.name=Gate fixture','-c','user.email=gate@example.invalid','commit','--quiet','-m','notes']);
    assert(gate.verifySavedExecution(root,test,proof,{...context,candidate:git(['rev-parse','HEAD'])}));
    const beforeEngine=gate.sourceFingerprint(root);
    fs.mkdirSync(path.join(root,'Global'));fs.writeFileSync(path.join(root,'Global','engine.config'),'changed');git(['add','Global/engine.config']);
    assert.notEqual(gate.sourceFingerprint(root),beforeEngine);
    assert.equal(gate.verifySavedExecution(root,test,proof,context),false);
    assert.equal(gate.verifiedUnittestOutput('Ran 1 test in 0.1s\nOK (skipped=1)',1),false);
    assert.equal(gate.verifiedUnittestOutput('Ran 0 tests in 0.1s\nOK',0),false);
  } finally { assert.equal(path.dirname(path.resolve(root)),path.resolve(os.tmpdir()));fs.rmSync(root,{recursive:true,force:true}); }
});
