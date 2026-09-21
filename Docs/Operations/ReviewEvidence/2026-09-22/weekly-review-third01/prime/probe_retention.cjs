// Read-only production analysis probe. Only this review directory receives output.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const cp = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../../../../../..');
const sourcePath = 'tools/msw/liveops/analysis.js';
const paths = [sourcePath, 'tools/msw/liveops/app.js', 'tools/msw/liveops/analysis.test.cjs'];
const git = (...args) => cp.execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const hashes = () => Object.fromEntries(paths.map(p => [p, hash(fs.readFileSync(path.join(root, p)))]));
const before = hashes(), headBefore = git('rev-parse', 'HEAD');
const working = fs.readFileSync(path.join(root, sourcePath), 'utf8');
const committed = cp.execFileSync('git', ['show', `HEAD:${sourcePath}`], {cwd:root, encoding:'utf8'});
const day = 86400000;
const born = Date.parse('2026-09-01T12:00:00Z');
const baseDay = Math.floor(born / day);
// Complete controlled activity up to Sep 3 00:00Z, NOT an assertion about real players.
const docs = [0,1].map(offset => ({kind:'DE_ACCOUNT_ACTIVITY',schemaVersion:1,
  worldId:'review-world',environment:'MAKER',profileCode:'review-profile',
  eventId:`review-profile:${baseDay+offset}`,dayUtc:baseDay+offset,
  atUtcMs:(baseDay+offset)*day,createdAtUtcMs:born,coverage:'DURABLE_UTC_ACTIVE_DAY'}));
const ndjson = docs.map(d => JSON.stringify(d)).join('\n');
function run(source, at) {
  class ProbeDate extends Date {static now(){return at;}}
  const context = vm.createContext({module:{exports:{}},Date:ProbeDate,TextDecoder,TextEncoder});
  vm.runInContext(source, context, {filename:sourcePath});
  const A=context.module.exports, c=new A.Collection();
  for(const d of A.parseDocuments(ndjson))c.ingest(d);
  // Exact app.js renderDurable call: no explicit asOf argument.
  const result=A.durableAnalysis(c.other, 'review-world/MAKER');
  return JSON.parse(JSON.stringify({openedAtUtc:new Date(at).toISOString(),
    documents:c.documents().length,cohort:result.cohorts[0],activity:result.activity[0]}));
}
const times=[Date.parse('2026-09-03T00:00:00Z'),Date.parse('2026-09-22T00:00:00Z')];
const cases = [ ['HEAD',committed], ['WORKTREE',working] ].map(([version,source])=>{
  const results=times.map(at=>run(source,at));
  assert.equal(results[0].cohort.retentionD7,null);
  assert.equal(results[1].cohort.retentionD7,0);
  assert.equal(results[0].cohort.maturedD7,0);
  assert.equal(results[1].cohort.maturedD7,1);
  assert.equal(results[0].documents,results[1].documents);
  return {version,results};
});
const after=hashes(),headAfter=git('rev-parse','HEAD');
assert.deepEqual(after,before,'Source changed during probe');
assert.equal(headAfter,headBefore,'HEAD changed during probe');
const result={kind:'READ_ONLY_REVIEW_RETENTION_PROBE',completedAt:new Date().toISOString(),
  headBefore,headAfter,sourceStable:true,sourceSha256:before,inputSha256:hash(ndjson),
  controlledObservationEndUtc:'2026-09-03T00:00:00Z',
  result:'CURRENT_BEHAVIOR_REPRODUCED_NOT_A_FIX',cases,
  boundary:'Actual analysis.js parsing/Collection/durableAnalysis in Node VM; controlled client clock; no browser, network, game DB or product writes.',
  workingTreeDiff:git('diff','--unified=2','HEAD','--',sourcePath)};
fs.writeFileSync(path.join(__dirname,'retention_result.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
