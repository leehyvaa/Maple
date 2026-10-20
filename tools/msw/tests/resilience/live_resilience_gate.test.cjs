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
test("generated source locations and native snapshot drift fail the source gate", () => {
  const calls=[];
  const result=gate.checkGeneratedArtifacts('synthetic-root',(command,args,options)=>{
    calls.push({command,args,options});
    return {status:args[0].includes('source_map')?1:0,stdout:'',stderr:'stale'};
  });
  assert.deepEqual(result.map(row=>row.status),['FAIL','PASS']);
  assert(calls.every(row=>row.args.at(-1)==='--check'&&row.options.cwd==='synthetic-root'));
  assert(calls.every(row=>!row.args.includes('--publish')));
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
