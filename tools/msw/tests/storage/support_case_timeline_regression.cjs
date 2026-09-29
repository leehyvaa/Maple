const assert=require('node:assert/strict');
const {timeline,select,subset}=require('../../liveops/support_case_timeline.js');
const anchor=1700000000000;
const bundle={kind:'DE_SUPPORT_CASE',schemaVersion:1,caseId:'test',clientCapturedAtUtcMs:anchor,submittedAtUtcMs:anchor+30000,
  inquiry:{incidentTime:'약 5분 전'},clientTimeline:[
    {evidenceId:'C1',secondsAgo:300,spanSeconds:0},
    {evidenceId:'C2',secondsAgo:170,spanSeconds:20},
    {evidenceId:'C3',secondsAgo:500,spanSeconds:0},
    {evidenceId:'C4'}, {evidenceId:'C5',secondsAgo:null}],
  serverResponses:{status:'CAPTURED',rows:[{requestId:'S1',atUtcMs:anchor-300000},
    {requestId:'S2',atUtcMs:anchor-420000},{requestId:'S3',atUtcMs:anchor+10000}]},
  submissionEvidence:{untouched:true}};
const original=JSON.stringify(bundle), info=timeline(bundle);
const chosen=select(info.rows,180,420);
assert.equal(chosen.length,6); // boundary, overlapping group, and unknown times included
assert(!chosen.some(r=>r.data.evidenceId==='C3'||r.data.requestId==='S3'));
assert.equal(info.rows.find(r=>r.data.requestId==='S1').newer,300); // not 330 after upload delay
assert.equal(info.rows.find(r=>r.data.evidenceId==='C1').utcMs,anchor-300000);
const filtered=subset(bundle,chosen,180,420,'digest');
assert.equal(filtered.kind,'DE_SUPPORT_CASE_FILTERED');
assert.equal(filtered.selection.unknownTimeRowsIncluded,2);
assert.equal(filtered.clientTimeline.length,4);
assert.equal(filtered.serverResponses.rows.length,2);
assert.deepEqual(filtered.submissionEvidence,bundle.submissionEvidence);
assert.equal(JSON.stringify(bundle),original);
assert.equal(select(info.rows,null,null).length,8);
assert.equal(select(info.rows,-15,0).filter(r=>r.source==='SERVER').length,1);
assert.throws(()=>select(info.rows,420,180));
assert.throws(()=>select(info.rows,NaN,180));
assert.equal(timeline({...bundle,clientCapturedAtUtcMs:undefined}).rows.find(r=>r.data.requestId==='S1').newer,330);
assert.equal(timeline({clientTimeline:[{secondsAgo:5}],serverResponses:{rows:[{atUtcMs:anchor}]}}).rows[1].newer,null);
assert.equal(timeline({clientTimeline:{},serverResponses:{rows:{}}}).rows.length,0);
console.log('timeline: range, overlap, unknown, legacy, delay, full-preservation checks passed');
