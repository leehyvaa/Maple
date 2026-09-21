'use strict';

const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const ROOT = path.resolve(__dirname, '../../../..');
const CLI = path.join(ROOT, 'tools/msw/storage_credit_report.cjs');
const {
  MAX_INPUT_BYTES,
  parseStorageCreditReport,
  parseArgs,
  runCli,
} = require('../../storage_credit_report.cjs');

test('parser contract matches authored ReportStorageMetrics and snapshot schema fields', () => {
  const source = fs.readFileSync(path.join(ROOT, 'RootDesk/MyDesk/Shared/Common/DiagnosticLogLogic.mlua'), 'utf8');
  for (const fragment of [
    'DE-STORAGE METRIC_WINDOW seconds=', 'buckets=', 'droppedPages=', 'instanceKnown=', 'generation=',
    'model=', 'actualBalanceKnown=false', 'DE-STORAGE METRIC instance=', 'site=', 'method=', 'group=',
    'reason=', 'calls=', 'completed=', 'pages=', 'estimatedCredits=', 'writeBytes=', 'returnedBytes=',
    'missing=', 'incompleteReads=', 'failures=', 'exhausted=', 'knownRetries=', 'lastCode=', 'lastError=',
    'elapsedMs=', 'maxElapsedMs=', 'schemaVersion = 1', 'model = "MSW_CREDIT_ESTIMATE_4000_V1"',
    'unverifiedChargeAttempts', 'latency = { 0, 0, 0, 0, 0, 0, 0 }',
    'group = "Get"', 'group = "Set"', 'group = "Delete"', 'group = "ListSorted"',
  ]) assert.match(source, new RegExp(fragment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
});

// Synthetic parser-unit fixture using the exact field names emitted by
// DiagnosticLogLogic.ReportStorageMetrics. Values are not production measurements.
function windowLine({ seconds, buckets = 1, instance = 11, instanceKnown = true, generation = 1,
  model = 'MSW_CREDIT_ESTIMATE_4000_V1' } = {}) {
  return `[SERVER] DE-STORAGE METRIC_WINDOW seconds=${seconds} buckets=${buckets} droppedPages=0 instance=${instance} instanceKnown=${instanceKnown} generation=${generation} model=${model} actualBalanceKnown=false`;
}

function metricLine({
  instance = 11, generation = 1, site = 'PLAYER_DIRTY', method = 'BatchSetAndWait', group = 'Set',
  reason = 'PERIODIC_5M_SERIALIZED', calls = 2, completed = 2, pages = 0, estimatedCredits = 7,
  writeBytes = 12000, returnedBytes = 0, missing = 0, incompleteReads = 0, failures = 1,
  exhausted = 0, knownRetries = 1, lastCode = 1000004, lastError = 1000004,
  elapsedMs = 30, maxElapsedMs = 20,
} = {}) {
  return `[SERVER] DE-STORAGE METRIC instance=${instance} generation=${generation} site=${site} method=${method} group=${group} reason=${reason} calls=${calls} completed=${completed} pages=${pages} estimatedCredits=${estimatedCredits} writeBytes=${writeBytes} returnedBytes=${returnedBytes} missing=${missing} incompleteReads=${incompleteReads} failures=${failures} exhausted=${exhausted} knownRetries=${knownRetries} lastCode=${lastCode} lastError=${lastError} elapsedMs=${elapsedMs} maxElapsedMs=${maxElapsedMs}`;
}

function snapshot({ instance = 91, generation = 3, seconds = 60 } = {}) {
  return {
    schemaVersion: 1,
    model: 'MSW_CREDIT_ESTIMATE_4000_V1',
    buckets: [{
      site: 'BOOTSTRAP_READ', methodName: 'BatchGetAndWait', group: 'Get', reason: 'OTHER',
      attempts: 2, completions: 1, failures: 1, exhausted: 1, notFound: 0, knownRetries: 1,
      pageLoads: 1, requestedKeys: 26, observedKeys: 25, missingKeys: 0,
      writeBytes: 0, returnedBytes: 4001, attemptedModelCredits: 27,
      incompleteReads: 1, unverifiedChargeAttempts: 1, lastResultCode: 1000005,
      lastErrorCode: 1000005, elapsedMs: 12, maxElapsedMs: 12,
      latency: [0, 1, 0, 0, 0, 0, 0], errors: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0],
    }],
    windowSeconds: seconds,
    actualPlatformBalanceKnown: false,
    droppedPageObservations: 0,
    instanceToken: instance,
    instanceTokenKnown: true,
    generation,
  };
}

test('repeated cumulative reports use only the latest complete instance+generation window', () => {
  const log = [
    windowLine({ seconds: 10 }),
    metricLine({ calls: 1, completed: 1, failures: 0, knownRetries: 0, estimatedCredits: 3, elapsedMs: 10, maxElapsedMs: 10, lastCode: 0, lastError: 0 }),
    windowLine({ seconds: 20 }),
    metricLine({ calls: 2, completed: 2, failures: 1, estimatedCredits: 7 }),
    // Exact repeated dump at the same cumulative point must not be summed again.
    windowLine({ seconds: 20 }),
    metricLine({ calls: 2, completed: 2, failures: 1, estimatedCredits: 7 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, true);
  assert.equal(report.selectedWindows.length, 1);
  assert.equal(report.totals.estimatedCredits, 7);
  assert.equal(report.totals.calls, 2);
  assert.equal(report.totals.failures, 1);
  assert.equal(report.totals.unfinished, 0);
  assert.equal(report.bySite.PLAYER_DIRTY.estimatedCredits, 7);
  assert.equal(report.byGroup.Set.calls, 2);
  assert.ok(report.warnings.some(row => row.code === 'DUPLICATE_REPORT'));
  assert.ok(report.limitations.some(text => text.includes('failed and unfinished attempts remain inside')));
  assert.equal(report.fieldAvailability.unverifiedChargeAttempts, false);
  assert.equal(report.fieldAvailability.failedAttemptCreditSplit, false);
  assert.equal(report.fieldAvailability.exactP95P99, false);
  assert.equal('p95' in report.totals, false);
  assert.equal('p99' in report.totals, false);
});

test('generation reset windows are independent while older repeated windows are ignored', () => {
  const log = [
    windowLine({ seconds: 30, generation: 4 }),
    metricLine({ generation: 4, estimatedCredits: 9, calls: 3, completed: 3, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0 }),
    windowLine({ seconds: 5, generation: 5 }),
    metricLine({ generation: 5, estimatedCredits: 2, calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 5, maxElapsedMs: 5 }),
    // Late old generation dump is independently deduped against generation 4.
    windowLine({ seconds: 20, generation: 4 }),
    metricLine({ generation: 4, estimatedCredits: 6, calls: 2, completed: 2, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 15, maxElapsedMs: 10 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, true);
  assert.deepEqual(report.selectedWindows.map(row => row.generation), [4, 5]);
  assert.equal(report.totals.estimatedCredits, 11);
  assert.deepEqual(report.epochTotals.map(row => row.totals.estimatedCredits), [9, 2]);
  assert.match(report.totalsScope, /distinct selected epochs/);
  assert.ok(report.warnings.some(row => row.code === 'OUT_OF_ORDER_WINDOW'));
  assert.ok(report.warnings.some(row => row.code === 'OUT_OF_ORDER_GENERATION'));
});

test('interleaved instances attach metrics by instance+generation', () => {
  const log = [
    windowLine({ seconds: 10, instance: 101, generation: 7 }),
    windowLine({ seconds: 12, instance: 202, generation: 9 }),
    metricLine({ instance: 202, generation: 9, site: 'SHARED_GET', method: 'GetAndWait', group: 'Get', reason: 'OTHER', estimatedCredits: 4, calls: 2, completed: 1, failures: 1, knownRetries: 0, elapsedMs: 4, maxElapsedMs: 4 }),
    metricLine({ instance: 101, generation: 7, site: 'SHARED_SET', method: 'SetAndWait', group: 'Set', reason: 'OTHER', estimatedCredits: 3, calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 2, maxElapsedMs: 2 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, true);
  assert.equal(report.selectedWindows.length, 2);
  assert.equal(report.totals.estimatedCredits, 7);
  assert.equal(report.totals.calls, 3);
  assert.equal(report.totals.unfinished, 1);
  assert.equal(report.byGroup.Get.estimatedCredits, 4);
  assert.equal(report.byGroup.Set.estimatedCredits, 3);
  const scenario = parseStorageCreditReport(log, { users: 2 }).scenario;
  assert.equal(scenario.windowComparisons.length, 2);
  assert.equal(scenario.combinedGroupRateComparison, null);
  assert.equal(scenario.crossWindowRateComparison, null);
  assert.equal(scenario.windowComparisons[0].groupComparisons.Set.assumedBudgetCreditsPerMinute, 120);
  assert.equal(scenario.windowComparisons[1].groupComparisons.Get.assumedBudgetCreditsPerMinute, 120);
});

test('incomplete windows and orphan metrics are excluded without converting their cost to zero', () => {
  const log = [
    windowLine({ seconds: 10, buckets: 2, instance: 31 }),
    metricLine({ instance: 31, estimatedCredits: 8 }),
    metricLine({ instance: 999, generation: 77, estimatedCredits: 100 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, true);
  assert.equal(report.selectedWindows.length, 0);
  assert.equal(report.totals.estimatedCredits, 0);
  assert.ok(report.warnings.some(row => row.code === 'INCOMPLETE_WINDOW'));
  assert.ok(report.warnings.some(row => row.code === 'UNKNOWN_WINDOW_METRIC'));
  assert.ok(report.limitations.some(text => text.includes('failed and unfinished attempts remain inside')));
});

test('unknown instance windows stay separate and do not enter dedupe-safe totals', () => {
  const log = [
    windowLine({ seconds: 10, instance: 0, instanceKnown: false }),
    metricLine({ instance: 0, estimatedCredits: 5, calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 1, maxElapsedMs: 1 }),
    windowLine({ seconds: 20, instance: 0, instanceKnown: false }),
    metricLine({ instance: 0, estimatedCredits: 9, calls: 2, completed: 2, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 2, maxElapsedMs: 1 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, true);
  assert.equal(report.totals.estimatedCredits, 0);
  assert.equal(report.unknownInstanceWindows.length, 2);
  assert.deepEqual(report.unknownInstanceEpochs.map(row => row.totals.estimatedCredits), [5, 9]);
  assert.ok(report.unknownInstanceEpochs.every(row => row.dedupeSafe === false));
  assert.ok(report.warnings.some(row => row.code === 'UNKNOWN_INSTANCE_SCOPE'));
  assert.equal(report.observabilityIncomplete, true);
});

test('duplicate bucket inside one report is rejected rather than double counted', () => {
  const log = [
    windowLine({ seconds: 10, buckets: 2 }),
    metricLine({ estimatedCredits: 4, calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0 }),
    metricLine({ estimatedCredits: 4, calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0 }),
  ].join('\n');
  const report = parseStorageCreditReport(log);
  assert.equal(report.ok, false);
  assert.equal(report.totals.estimatedCredits, 0);
  assert.ok(report.errors.some(row => row.code === 'DUPLICATE_BUCKET'));
});

test('empty, dropped-page, incomplete-read and unfinished conditions are explicit coverage flags', () => {
  const empty = parseStorageCreditReport(windowLine({ seconds: 4, buckets: 0 }));
  assert.equal(empty.ok, true);
  assert.deepEqual(empty.selectedWindows[0].coverageFlags, ['EMPTY_WINDOW']);
  assert.equal(empty.observabilityIncomplete, true);

  const incomplete = [
    windowLine({ seconds: 10 }).replace('droppedPages=0', 'droppedPages=2'),
    metricLine({ calls: 3, completed: 2, incompleteReads: 1, failures: 1, estimatedCredits: 10 }),
  ].join('\n');
  const report = parseStorageCreditReport(incomplete);
  assert.equal(report.ok, true);
  assert.deepEqual(report.selectedWindows[0].coverageFlags.sort(),
    ['DROPPED_PAGE_OBSERVATIONS', 'INCOMPLETE_READS', 'UNFINISHED_CALLS'].sort());
  assert.equal(report.totals.estimatedCredits, 10);
  assert.equal(report.totals.unfinished, 1);
  assert.equal(report.observabilityIncomplete, true);
});

test('snapshot schema carries unfinished and unverified failures without invented percentiles', () => {
  const report = parseStorageCreditReport(JSON.stringify(snapshot()));
  assert.equal(report.ok, true);
  assert.equal(report.inputKind, 'snapshot-json');
  assert.equal(report.totals.estimatedCredits, 27);
  assert.equal(report.totals.calls, 2);
  assert.equal(report.totals.completed, 1);
  assert.equal(report.totals.unfinished, 1);
  assert.equal(report.totals.failures, 1);
  assert.equal(report.totals.incompleteReads, 1);
  assert.equal(report.totals.unverifiedChargeAttempts, 1);
  assert.equal(report.totals.unverifiedChargeAttemptsKnown, true);
  assert.equal(report.fieldAvailability.unverifiedChargeAttempts, true);
  assert.equal(report.fieldAvailability.latencyHistogram, true);
  assert.equal('p95' in report.totals, false);
});

test('malformed completed counter and abnormal snapshot counters fail closed', () => {
  const malformedLog = [
    windowLine({ seconds: 10 }),
    metricLine().replace('completed=2', 'completed=true'),
  ].join('\n');
  const logReport = parseStorageCreditReport(malformedLog);
  assert.equal(logReport.ok, false);
  assert.ok(logReport.errors.some(row => row.code === 'INVALID_INTEGER' && row.detail.includes('completed')));

  const badSnapshot = snapshot();
  badSnapshot.buckets[0].completions = 3;
  const snapshotReport = parseStorageCreditReport(JSON.stringify(badSnapshot));
  assert.equal(snapshotReport.ok, false);
  assert.ok(snapshotReport.errors.some(row => row.code === 'COUNTER_INVARIANT'));
});

test('scenario compares independent group budgets and never creates a combined rate or balance', () => {
  const log = [
    windowLine({ seconds: 60, buckets: 5 }),
    metricLine({ site: 'PLAYER_DIRTY', method: 'BatchSetAndWait', group: 'Set', estimatedCredits: 350,
      calls: 10, completed: 10, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 100, maxElapsedMs: 20 }),
    metricLine({ site: 'SHARED_GET', method: 'GetAndWait', group: 'Get', reason: 'OTHER', estimatedCredits: 350,
      calls: 10, completed: 10, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 100, maxElapsedMs: 20 }),
    metricLine({ site: 'USER_JSON_DELETE', method: 'DeleteAndWait', group: 'Delete', reason: 'OTHER', estimatedCredits: 100,
      calls: 10, completed: 10, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 100, maxElapsedMs: 20 }),
    metricLine({ site: 'SNAPSHOT_QUERY', method: 'GetSortedAndWait', group: 'ListSorted', reason: 'OTHER', estimatedCredits: 100,
      calls: 10, completed: 10, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 100, maxElapsedMs: 20 }),
    metricLine({ site: 'OTHER', method: 'FutureList', group: 'List', reason: 'OTHER', estimatedCredits: 60,
      calls: 10, completed: 10, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 100, maxElapsedMs: 20 }),
  ].join('\n');
  const report = parseStorageCreditReport(log, { users: 25 });
  assert.equal(report.ok, true);
  assert.equal(report.scenario.scenarioOnly, true);
  assert.equal(report.scenario.windowComparisons.length, 1);
  const groups = report.scenario.windowComparisons[0].groupComparisons;
  assert.equal(groups.Set.assumedBudgetCreditsPerMinute, 350);
  assert.equal(groups.Set.observedEstimatedCreditsPerMinute, 350);
  assert.equal(groups.Set.differenceCreditsPerMinute, 0);
  assert.equal(groups.Get.assumedBudgetCreditsPerMinute, 350);
  assert.equal(groups.Get.differenceCreditsPerMinute, 0);
  assert.equal(groups.Delete.assumedBudgetCreditsPerMinute, 100);
  assert.equal(groups.Delete.differenceCreditsPerMinute, 0);
  assert.equal(groups.ListSorted.assumedBudgetCreditsPerMinute, 100);
  assert.equal(groups.List.assumedBudgetCreditsPerMinute, 60);
  assert.deepEqual(report.scenario.groupBudgetPolicy.ListDataStorage, { base: 10, perUser: 2 });
  assert.deepEqual(report.scenario.groupBudgetPolicy.DeleteDataStorage, { base: 10, perUser: 2 });
  assert.equal(report.scenario.windowComparisons[0].diagnosticTotalEstimatedCredits, 960);
  assert.equal(report.scenario.windowComparisons[0].combinedGroupRateComparison, null);
  assert.equal(report.scenario.combinedGroupRateComparison, null);
  assert.equal(report.scenario.coverageIncomplete, false);
  assert.equal(report.scenario.actualPlatformBalanceKnown, false);
  assert.equal(report.scenario.operationalPassClaimed, false);
});

test('unknown group has no budget comparison and unknown model disables budget interpretation', () => {
  const unknownGroup = [
    windowLine({ seconds: 60 }),
    metricLine({ group: 'FutureGroup', method: 'FutureMethod', estimatedCredits: 25,
      calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 1, maxElapsedMs: 1 }),
  ].join('\n');
  const first = parseStorageCreditReport(unknownGroup, { users: 25 });
  assert.equal(first.ok, true);
  const future = first.scenario.windowComparisons[0].groupComparisons.FutureGroup;
  assert.equal(future.assumedBudgetCreditsPerMinute, null);
  assert.equal(future.differenceCreditsPerMinute, null);
  assert.deepEqual(future.coverageFlags, ['UNKNOWN_BUDGET_GROUP']);
  assert.ok(first.warnings.some(row => row.code === 'UNKNOWN_BUDGET_GROUP'));
  assert.equal(first.scenario.coverageIncomplete, true);

  const unknownModel = [
    windowLine({ seconds: 60, model: 'FUTURE_CREDIT_MODEL' }),
    metricLine({ group: 'Set', estimatedCredits: 10, calls: 1, completed: 1, failures: 0,
      knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 1, maxElapsedMs: 1 }),
  ].join('\n');
  const second = parseStorageCreditReport(unknownModel, { users: 25 });
  assert.equal(second.ok, true);
  const set = second.scenario.windowComparisons[0].groupComparisons.Set;
  assert.equal(set.observedEstimatedCreditsPerMinute, 10);
  assert.equal(set.assumedBudgetCreditsPerMinute, null);
  assert.equal(set.differenceCreditsPerMinute, null);
  assert.equal(set.modelInterpretationGuaranteed, false);
  assert.ok(set.coverageFlags.includes('UNKNOWN_CREDIT_MODEL'));
  assert.ok(second.warnings.some(row => row.code === 'UNKNOWN_CREDIT_MODEL' && row.detail.includes('not guaranteed')));
  assert.equal(second.observabilityIncomplete, true);
});

test('snapshot finite numbers reject null boolean objects and unsafe magnitude', () => {
  for (const value of [null, true, false, {}, Number.MAX_VALUE]) {
    const bad = snapshot();
    bad.windowSeconds = value;
    const report = parseStorageCreditReport(JSON.stringify(bad));
    assert.equal(report.ok, false, `value=${String(value)}`);
    assert.ok(report.errors.some(row => row.code === 'INVALID_NUMBER'), `value=${String(value)}`);
  }
});

test('duplicate log fields are structural errors and aggregate overflow fails closed', () => {
  const duplicate = [
    windowLine({ seconds: 10 }),
    `${metricLine({ calls: 1, completed: 1, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0 })} calls=99`,
  ].join('\n');
  const duplicateReport = parseStorageCreditReport(duplicate);
  assert.equal(duplicateReport.ok, false);
  assert.ok(duplicateReport.errors.some(row => row.code === 'DUPLICATE_FIELD'));

  const overflowing = snapshot();
  overflowing.buckets[0].attemptedModelCredits = Number.MAX_SAFE_INTEGER;
  overflowing.buckets.push({ ...overflowing.buckets[0], site: 'LEGACY_BOOTSTRAP_READ' });
  const overflowReport = parseStorageCreditReport(JSON.stringify(overflowing));
  assert.equal(overflowReport.ok, false);
  assert.ok(overflowReport.errors.some(row => row.code === 'AGGREGATE_OVERFLOW'));
});

test('scenario rate overflow fails closed instead of emitting an unsafe combined number', () => {
  const log = [
    windowLine({ seconds: 0.000001 }),
    metricLine({ estimatedCredits: Number.MAX_SAFE_INTEGER, calls: 1, completed: 1, failures: 0,
      knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 1, maxElapsedMs: 1 }),
  ].join('\n');
  const report = parseStorageCreditReport(log, { users: 1 });
  assert.equal(report.ok, false);
  assert.equal(report.scenario.windowComparisons[0].groupComparisons.Set.observedEstimatedCreditsPerMinute, null);
  assert.ok(report.errors.some(row => row.code === 'RATE_OVERFLOW'));
});

test('input size, CLI arguments, path range and execution errors are bounded', () => {
  const tooLarge = parseStorageCreditReport(Buffer.alloc(MAX_INPUT_BYTES + 1, 0x20));
  assert.equal(tooLarge.ok, false);
  assert.equal(tooLarge.errors[0].code, 'INPUT_TOO_LARGE');
  assert.throws(() => parseArgs(['--users', '-1']), /non-negative integer/);
  assert.throws(() => parseArgs(['a.log', 'b.log']), /only one input file/);

  let output = '';
  const status = runCli(['../outside.log'], {
    cwd: ROOT,
    stdout: { write(chunk) { output += chunk; } },
  });
  assert.equal(status, 1);
  const error = JSON.parse(output);
  assert.equal(error.ok, false);
  assert.equal(error.errors[0].code, 'CLI_ERROR');
  assert.match(error.errors[0].detail, /within the current working directory/);
});

test('CLI reads stdin, writes JSON only, and accepts --users', () => {
  const input = [
    windowLine({ seconds: 60 }),
    metricLine({ estimatedCredits: 20, calls: 2, completed: 2, failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 10, maxElapsedMs: 5 }),
  ].join('\n');
  const child = spawnSync(process.execPath, [CLI, '--users', '3'], {
    cwd: ROOT,
    input,
    encoding: 'utf8',
  });
  assert.equal(child.status, 0, child.stderr || child.stdout);
  assert.equal(child.stderr, '');
  const report = JSON.parse(child.stdout);
  assert.equal(report.ok, true);
  assert.equal(report.totals.estimatedCredits, 20);
  const set = report.scenario.windowComparisons[0].groupComparisons.Set;
  assert.equal(set.assumedBudgetCreditsPerMinute, 130);
  assert.equal(set.observedEstimatedCreditsPerMinute, 20);
});

test('snapshot counters enforce the same invariants as log counters', () => {
  for (const patch of [{ exhausted: 2 }, { knownRetries: 3 }, { maxElapsedMs: 13 }]) {
    const input = snapshot();
    Object.assign(input.buckets[0], patch);
    const report = parseStorageCreditReport(JSON.stringify(input));
    assert.equal(report.ok, false, JSON.stringify(patch));
    assert.ok(report.errors.some(row => row.code === 'COUNTER_INVARIANT'));
  }
});

test('present histograms must be arrays with exact completed and failed sample totals', () => {
  for (const field of ['latency', 'errors']) {
    for (const value of [null, '0,1,0,0,0,0,0', {}, [1], Array(field === 'latency' ? 7 : 10).fill(0)]) {
      const input = snapshot();
      input.buckets[0][field] = value;
      const report = parseStorageCreditReport(JSON.stringify(input));
      assert.equal(report.ok, false, `${field}=${JSON.stringify(value)}`);
      assert.ok(report.errors.some(row => row.code === 'INVALID_HISTOGRAM'));
    }
  }
});

test('optional missing histograms do not claim availability or synthesize quantiles', () => {
  const input = snapshot();
  delete input.buckets[0].latency;
  delete input.buckets[0].errors;
  const report = parseStorageCreditReport(JSON.stringify(input));
  assert.equal(report.ok, true);
  assert.equal(report.fieldAvailability.latencyHistogram, false);
  const distribution = report.latencyByEpoch[0].byGroup.Get;
  assert.equal(distribution.distributionComplete, false);
  assert.equal(distribution.percentileRanges, null);
  assert.equal(report.fieldAvailability.exactP95P99, false);
});

test('latency ranges retain long tail, failures and overflow without exact percentile claims', () => {
  const input = snapshot();
  Object.assign(input.buckets[0], {
    attempts: 100, completions: 100, failures: 1, exhausted: 1, pageLoads: 0,
    incompleteReads: 0, elapsedMs: 200000, maxElapsedMs: 15000,
    latency: [50, 40, 0, 0, 0, 5, 5],
  });
  const report = parseStorageCreditReport(JSON.stringify(input));
  assert.equal(report.ok, true);
  const distribution = report.latencyByEpoch[0].byGroup.Get;
  assert.equal(distribution.distributionComplete, true);
  assert.equal(distribution.recordedSamples, 100);
  assert.deepEqual(distribution.histogram, [50, 40, 0, 0, 0, 5, 5]);
  assert.deepEqual(distribution.percentileRanges.p50,
    { lowerMs: 0, lowerInclusive: true, upperMs: 10 });
  assert.deepEqual(distribution.percentileRanges.p95,
    { lowerMs: 1000, lowerInclusive: false, upperMs: 10000 });
  assert.deepEqual(distribution.percentileRanges.p99,
    { lowerMs: 10000, lowerInclusive: false, upperMs: null });
  assert.equal(report.fieldAvailability.exactP95P99, false);
  assert.equal('p95' in report.totals, false);
});

test('extended native log fields preserve histograms and unverified-charge counts', () => {
  const input = [windowLine({ seconds: 60 }),
    metricLine() + ' latency=1,1,0,0,0,0,0 errors=0,0,0,0,1,0,0,0,0,0 unverifiedCharges=1'].join('\n');
  const report = parseStorageCreditReport(input);
  assert.equal(report.ok, true);
  assert.equal(report.totals.unverifiedChargeAttempts, 1);
  assert.equal(report.fieldAvailability.unverifiedChargeAttempts, true);
  assert.equal(report.fieldAvailability.latencyHistogram, true);
  assert.equal(report.latencyByEpoch[0].bySite.PLAYER_DIRTY.recordedSamples, 2);
  assert.deepEqual(report.latencyByEpoch[0].byGroup.Set.percentileRanges.p95,
    { lowerMs: 10, lowerInclusive: false, upperMs: 50 });
});

test('malformed extended log histograms fail instead of masquerading as legacy logs', () => {
  for (const suffix of [' latency=', ' latency=0,0,0,0,0,0,0',
    ' latency=2,0,0,0,0,0,true', ' errors=0,0,0,0,0,0,0,0,0,0', ' unverifiedCharges=2']) {
    const report = parseStorageCreditReport([windowLine({ seconds: 60 }), metricLine() + suffix].join('\n'));
    assert.equal(report.ok, false, suffix);
  }
});

test('a missing bucket histogram prevents a complete group percentile report', () => {
  const input = [windowLine({ seconds: 60, buckets: 2 }),
    metricLine() + ' latency=1,1,0,0,0,0,0',
    metricLine({ site: 'SHARED_SET' })].join('\n');
  const report = parseStorageCreditReport(input);
  assert.equal(report.ok, true);
  assert.equal(report.fieldAvailability.latencyHistogram, false);
  const distribution = report.latencyByEpoch[0].byGroup.Set;
  assert.equal(distribution.recordedSamples, 2);
  assert.equal(distribution.unavailableBucketCount, 1);
  assert.equal(distribution.distributionComplete, false);
  assert.equal(distribution.percentileRanges, null);
});

test('zero-completion histograms have no fabricated latency percentile', () => {
  const input = snapshot();
  Object.assign(input.buckets[0], { completions: 0, failures: 0, exhausted: 0,
    unverifiedChargeAttempts: 0, elapsedMs: 0, maxElapsedMs: 0,
    latency: Array(7).fill(0), errors: Array(10).fill(0) });
  const report = parseStorageCreditReport(JSON.stringify(input));
  assert.equal(report.ok, true);
  assert.equal(report.latencyByEpoch[0].byGroup.Get.recordedSamples, 0);
  assert.equal(report.latencyByEpoch[0].byGroup.Get.percentileRanges, null);
});

test('epoch latency distributions are never pooled across generations or instances', () => {
  const a = snapshot({ instance: 11, generation: 1 });
  const b = snapshot({ instance: 11, generation: 2 });
  const c = snapshot({ instance: 22, generation: 1 });
  b.buckets[0].latency = [1, 0, 0, 0, 0, 0, 0];
  c.buckets[0].latency = [0, 0, 0, 0, 0, 0, 1];
  const report = parseStorageCreditReport(JSON.stringify([a, b, c]));
  assert.equal(report.ok, true);
  assert.deepEqual(report.latencyByEpoch.map(epoch => epoch.byGroup.Get.percentileRanges.p99.upperMs),
    [50, 10, null]);
  assert.equal('latency' in report.totals, false);
});

function activityLine(overrides = {}) {
  return metricLine({ site: 'ACCOUNT_OPERATION', method: 'Activity', group: 'Observation',
    calls: 1, completed: 1, pages: 0, estimatedCredits: 0, writeBytes: 0, returnedBytes: 0,
    failures: 0, knownRetries: 0, lastCode: 0, lastError: 0, elapsedMs: 125, maxElapsedMs: 125,
    ...overrides });
}

test('activity phases are excluded from all native credit, call and budget totals', () => {
  const input = [windowLine({ seconds: 60, buckets: 2 }), metricLine(),
    activityLine() + ' latency=0,0,0,1,0,0,0'].join('\n');
  const report = parseStorageCreditReport(input, { users: 25 });
  assert.equal(report.ok, true);
  assert.equal(report.totals.calls, 2);
  assert.equal(report.totals.estimatedCredits, 7);
  assert.equal(report.byGroup.Observation, undefined);
  assert.equal(report.bySite.ACCOUNT_OPERATION, undefined);
  assert.equal(report.scenario.windowComparisons[0].groupComparisons.Observation, undefined);
  assert.equal(report.latencyByEpoch[0].byGroup.Observation, undefined);
  const activity = report.activityByEpoch[0].activities[0];
  assert.equal(activity.site, 'ACCOUNT_OPERATION');
  assert.equal(activity.calls, 1);
  assert.deepEqual(activity.percentileRanges.p95,
    { lowerMs: 100, lowerInclusive: false, upperMs: 250 });
});

test('unfinished and no-I/O activities remain visible without fabricating native calls', () => {
  const input = [windowLine({ seconds: 60 }),
    activityLine({ site: 'LOGIN_TOTAL', completed: 0, elapsedMs: 0, maxElapsedMs: 0 })].join('\n');
  const report = parseStorageCreditReport(input);
  assert.equal(report.ok, true);
  assert.equal(report.totals.calls, 0);
  assert.equal(report.totals.unfinished, 0);
  assert.equal(report.totals.estimatedCredits, 0);
  assert.ok(report.warnings.some(row => row.code === 'EMPTY_WINDOW'));
  assert.ok(!report.warnings.some(row => row.code === 'UNFINISHED_CALLS'));
  assert.equal(report.activityByEpoch[0].activities[0].unfinished, 1);
});

test('activity labels cannot hide charged native calls from the budget report', () => {
  for (const patch of [{ estimatedCredits: 1 }, { writeBytes: 1 }, { method: 'SetAndWait' }, { group: 'Set' }]) {
    const report = parseStorageCreditReport([windowLine({ seconds: 60 }), activityLine(patch)].join('\n'));
    assert.equal(report.ok, false, JSON.stringify(patch));
    assert.ok(report.errors.some(row => row.code === 'COUNTER_INVARIANT'));
  }
});

test('missing windows and orphan metrics cannot report complete scenario coverage', () => {
  for (const input of [
    [windowLine({ seconds: 60, buckets: 2 }), metricLine()].join('\n'),
    [windowLine({ seconds: 60 }), metricLine(), metricLine({ instance: 999 })].join('\n'),
  ]) {
    const report = parseStorageCreditReport(input, { users: 25 });
    assert.equal(report.observabilityIncomplete, true);
    assert.equal(report.scenario.coverageIncomplete, true);
    assert.equal(report.scenario.operationalPassClaimed, false);
  }
});

test('zero elapsed time does not establish complete rate coverage', () => {
  const report = parseStorageCreditReport([windowLine({ seconds: 0 }), metricLine()].join('\n'), { users: 25 });
  assert.equal(report.scenario.coverageIncomplete, true);
  assert.equal(report.scenario.windowComparisons[0].groupComparisons.Set.observedEstimatedCreditsPerMinute, null);
});

test('cumulative counters cannot decrease or lose buckets within one generation', () => {
  for (const mode of ['credit', 'bucket', 'histogram']) {
    const first = snapshot({ seconds: 60 });
    const second = snapshot({ seconds: 90 });
    if (mode === 'credit') second.buckets[0].attemptedModelCredits = 1;
    if (mode === 'bucket') first.buckets.push({ ...first.buckets[0], site: 'LEGACY_BOOTSTRAP_READ' });
    if (mode === 'histogram') second.buckets[0].latency = [1, 0, 0, 0, 0, 0, 0];
    for (const rows of [[first, second], [second, first]]) {
      const report = parseStorageCreditReport(JSON.stringify(rows), { users: 25 });
      assert.equal(report.ok, false, mode);
      assert.ok(report.errors.some(row => row.code === 'COUNTER_REGRESSION'), mode);
      assert.equal(report.scenario.coverageIncomplete, true, mode);
    }
  }
});

test('completed reads may legitimately reduce outstanding counters', () => {
  const first = snapshot({ seconds: 60 });
  const second = snapshot({ seconds: 90 });
  second.buckets[0].incompleteReads = 0;
  second.buckets[0].completions = 2;
  second.buckets[0].latency = [1, 1, 0, 0, 0, 0, 0];
  const report = parseStorageCreditReport(JSON.stringify([first, second]));
  assert.equal(report.ok, true);
  assert.equal(report.totals.unfinished, 0);
  assert.equal(report.totals.incompleteReads, 0);
});

test('stream reader stops after the first byte beyond the input limit', () => {
  const { readBoundedInput } = require('../../storage_credit_report.cjs');
  let bytesRead = 0;
  const source = { readSync(fd, buffer, offset, count) {
    assert.equal(fd, 7);
    assert.ok(count <= 65536);
    buffer.fill(0x61, offset, offset + count);
    bytesRead += count;
    return count;
  } };
  assert.throws(() => readBoundedInput(7, source), /input exceeds/);
  assert.equal(bytesRead, MAX_INPUT_BYTES + 1);
});

test('bounded stream reader handles partial reads empty input and exact limit', () => {
  const { readBoundedInput } = require('../../storage_credit_report.cjs');
  for (const size of [0, 17, MAX_INPUT_BYTES]) {
    let remaining = size;
    const source = { readSync(fd, buffer, offset, count) {
      const amount = Math.min(remaining, count, 8191);
      buffer.fill(0x62, offset, offset + amount);
      remaining -= amount;
      return amount;
    } };
    const result = readBoundedInput(0, source);
    assert.equal(result.length, size);
    assert.equal(remaining, 0);
    assert.ok(result.every(value => value === 0x62));
  }
});
