#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');

const MAX_INPUT_BYTES = 8 * 1024 * 1024;
const MAX_BUCKETS_PER_WINDOW = 256;
const SNAPSHOT_SCHEMA_VERSION = 1;
const CREDIT_MODEL = 'MSW_CREDIT_ESTIMATE_4000_V1';
const LATENCY_UPPER_MS = Object.freeze([10, 50, 100, 250, 1000, 10000, null]);
const GROUP_BUDGETS = Object.freeze({
  Get: { base: 100, perUser: 10 },
  Set: { base: 100, perUser: 10 },
  Delete: { base: 50, perUser: 2 },
  ListSorted: { base: 50, perUser: 2 },
  List: { base: 10, perUser: 2 },
  ListDataStorage: { base: 10, perUser: 2 },
  DeleteDataStorage: { base: 10, perUser: 2 },
});

const HELP = `Usage: node tools/msw/storage_credit_report.cjs [--users N] [input-file]

Parse DiagnosticLogLogic.ReportStorageMetrics output or a StorageMetricsSnapshot JSON value.
If input-file is omitted, input is read from stdin. JSON is written to stdout.

Options:
  --users N   Add scenario-only per-group comparisons. N is operator-supplied world-wide
              connected users and is not measured. Independent per-minute budgets:
              Get/Set = 100 + 10*N; Delete/ListSorted = 50 + 2*N;
              List/ListDataStorage/DeleteDataStorage = 10 + 2*N.
              Group rates and budgets are never combined into one balance comparison.
  -h, --help  Show this help.

The report is an offline estimate. It never queries DataStorage or a platform credit balance.`;

function issue(list, code, detail, extra = {}) {
  list.push({ code, detail, ...extra });
}

function integerToken(value, name, issues, context, { min = 0, max = Number.MAX_SAFE_INTEGER } = {}) {
  if (typeof value === 'number') {
    if (!Number.isSafeInteger(value) || value < min || value > max) {
      issue(issues, 'INVALID_INTEGER', `${name} must be a safe integer in [${min}, ${max}]`, context);
      return null;
    }
    return value;
  }
  if (typeof value !== 'string' || !/^-?\d+$/.test(value)) {
    issue(issues, 'INVALID_INTEGER', `${name} must be an integer`, context);
    return null;
  }
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed) || parsed < min || parsed > max) {
    issue(issues, 'INVALID_INTEGER', `${name} must be a safe integer in [${min}, ${max}]`, context);
    return null;
  }
  return parsed;
}

function finiteToken(value, name, issues, context, { min = 0, max = Number.MAX_SAFE_INTEGER } = {}) {
  if (typeof value !== 'string' && typeof value !== 'number') {
    issue(issues, 'INVALID_NUMBER', `${name} must be a string or number`, context);
    return null;
  }
  if (typeof value === 'string' && !/^-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(value)) {
    issue(issues, 'INVALID_NUMBER', `${name} must be a finite number`, context);
    return null;
  }
  const parsed = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(parsed) || parsed < min || parsed > max) {
    issue(issues, 'INVALID_NUMBER', `${name} must be a finite number in [${min}, ${max}]`, context);
    return null;
  }
  return parsed;
}

function booleanToken(value, name, issues, context) {
  if (value === true || value === false) return value;
  if (value === 'true') return true;
  if (value === 'false') return false;
  issue(issues, 'INVALID_BOOLEAN', `${name} must be true or false`, context);
  return null;
}

function stringToken(value, name, issues, context) {
  if (typeof value !== 'string' || value.length === 0 || /\s/.test(value)) {
    issue(issues, 'INVALID_TOKEN', `${name} must be a non-empty token without whitespace`, context);
    return null;
  }
  return value;
}

function parseFields(text, issues, context) {
  const fields = Object.create(null);
  for (const part of text.trim().split(/\s+/)) {
    const at = part.indexOf('=');
    if (at <= 0) continue;
    const key = part.slice(0, at);
    if (Object.prototype.hasOwnProperty.call(fields, key)) {
      issue(issues, 'DUPLICATE_FIELD', `duplicate field ${key}`, context);
      continue;
    }
    fields[key] = part.slice(at + 1);
  }
  return fields;
}

function histogramValue(value, name, size, expectedTotal, issues, context, fromLog = false) {
  // Old reports may omit histograms. Present-but-malformed data is not an old report.
  if (value === undefined) return null;
  let bins = value;
  if (fromLog && typeof value === 'string' && /^\d+(?:,\d+)*$/.test(value)) {
    bins = value.split(',').map(Number);
  }
  if (!Array.isArray(bins) || bins.length !== size ||
      bins.some(count => !Number.isSafeInteger(count) || count < 0)) {
    issue(issues, 'INVALID_HISTOGRAM', `${name} must contain ${size} non-negative safe integer bins`, context);
    return null;
  }
  const total = bins.reduce((sum, count) => sum + BigInt(count), 0n);
  if (total !== BigInt(expectedTotal)) {
    issue(issues, 'INVALID_HISTOGRAM', `${name} sample total must equal ${expectedTotal}`, context);
    return null;
  }
  return [...bins];
}

function validateCounterInvariants(metric, issues, context) {
  if (metric.completed > metric.calls) issue(issues, 'COUNTER_INVARIANT', 'completed exceeds calls', context);
  if (metric.failures > metric.completed) issue(issues, 'COUNTER_INVARIANT', 'failures exceeds completed', context);
  if (metric.pages > metric.calls) issue(issues, 'COUNTER_INVARIANT', 'pages exceeds calls', context);
  if (metric.exhausted > metric.failures) issue(issues, 'COUNTER_INVARIANT', 'exhausted exceeds failures', context);
  if (metric.knownRetries > metric.calls) issue(issues, 'COUNTER_INVARIANT', 'knownRetries exceeds calls', context);
  if (metric.unverifiedChargeAttempts !== null && metric.unverifiedChargeAttempts > metric.failures) {
    issue(issues, 'COUNTER_INVARIANT', 'unverifiedChargeAttempts exceeds failures', context);
  }
  if (metric.maxElapsedMs > metric.elapsedMs && metric.calls > 0) {
    issue(issues, 'COUNTER_INVARIANT', 'maxElapsedMs exceeds cumulative elapsedMs', context);
  }
  if (metric.method === 'Activity' || metric.group === 'Observation') {
    if (!isActivityMetric(metric) || metric.estimatedCredits !== 0 || metric.writeBytes !== 0 ||
        metric.returnedBytes !== 0 || metric.pages !== 0 || metric.missing !== 0 || metric.incompleteReads !== 0) {
      issue(issues, 'COUNTER_INVARIANT', 'Activity observations cannot represent or charge native I/O', context);
    }
  }
}

function isActivityMetric(metric) {
  return metric.method === 'Activity' && metric.group === 'Observation';
}

function parseWindowFields(fields, issues, context) {
  const window = {
    seconds: finiteToken(fields.seconds, 'seconds', issues, context),
    expectedBuckets: integerToken(fields.buckets, 'buckets', issues, context, { min: 0, max: MAX_BUCKETS_PER_WINDOW }),
    droppedPages: integerToken(fields.droppedPages, 'droppedPages', issues, context),
    instance: integerToken(fields.instance, 'instance', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    instanceKnown: booleanToken(fields.instanceKnown, 'instanceKnown', issues, context),
    generation: integerToken(fields.generation, 'generation', issues, context),
    model: stringToken(fields.model, 'model', issues, context),
    actualBalanceKnown: booleanToken(fields.actualBalanceKnown, 'actualBalanceKnown', issues, context),
  };
  return Object.values(window).some(value => value === null) ? null : window;
}

function parseMetricFields(fields, issues, context) {
  const required = {
    instance: integerToken(fields.instance, 'instance', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    generation: integerToken(fields.generation, 'generation', issues, context),
    site: stringToken(fields.site, 'site', issues, context),
    method: stringToken(fields.method, 'method', issues, context),
    group: stringToken(fields.group, 'group', issues, context),
    reason: stringToken(fields.reason, 'reason', issues, context),
    calls: integerToken(fields.calls, 'calls', issues, context),
    completed: integerToken(fields.completed, 'completed', issues, context),
    pages: integerToken(fields.pages, 'pages', issues, context),
    estimatedCredits: integerToken(fields.estimatedCredits, 'estimatedCredits', issues, context),
    writeBytes: integerToken(fields.writeBytes, 'writeBytes', issues, context),
    returnedBytes: integerToken(fields.returnedBytes, 'returnedBytes', issues, context),
    missing: integerToken(fields.missing, 'missing', issues, context),
    incompleteReads: integerToken(fields.incompleteReads, 'incompleteReads', issues, context),
    failures: integerToken(fields.failures, 'failures', issues, context),
    exhausted: integerToken(fields.exhausted, 'exhausted', issues, context),
    knownRetries: integerToken(fields.knownRetries, 'knownRetries', issues, context),
    lastCode: integerToken(fields.lastCode, 'lastCode', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    lastError: integerToken(fields.lastError, 'lastError', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    elapsedMs: finiteToken(fields.elapsedMs, 'elapsedMs', issues, context),
    maxElapsedMs: finiteToken(fields.maxElapsedMs, 'maxElapsedMs', issues, context),
  };
  if (Object.values(required).some(value => value === null)) return null;
  const metric = { ...required, unverifiedChargeAttempts: null };
  const issueCount = issues.length;
  if (fields.unverifiedCharges !== undefined) {
    metric.unverifiedChargeAttempts = integerToken(fields.unverifiedCharges, 'unverifiedCharges', issues, context);
  }
  metric.latencyHistogram = histogramValue(fields.latency, 'latency', 7, metric.completed, issues, context, true);
  metric.errorHistogram = histogramValue(fields.errors, 'errors', 10, metric.failures, issues, context, true);
  validateCounterInvariants(metric, issues, context);
  if (issues.length !== issueCount) return null;
  metric.unfinished = Math.max(0, metric.calls - metric.completed);
  return metric;
}

function bucketIdentity(bucket) {
  return `${bucket.site}|${bucket.method}|${bucket.group}|${bucket.reason}`;
}

function canonicalBuckets(buckets) {
  return JSON.stringify([...buckets].sort((a, b) => bucketIdentity(a).localeCompare(bucketIdentity(b))));
}

function parseLog(text, issues) {
  const windows = [];
  const openByKey = new Map();
  let sequence = 0;
  const lines = text.split(/\r?\n/);

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    const windowMatch = line.match(/DE-STORAGE METRIC_WINDOW\s+(.+)$/);
    if (windowMatch) {
      const context = { line: index + 1 };
      const parsed = parseWindowFields(parseFields(windowMatch[1], issues, context), issues, context);
      if (!parsed) continue;
      sequence += 1;
      const key = `${parsed.instance}|${parsed.generation}`;
      const previous = openByKey.get(key);
      if (previous && !previous.complete) {
        previous.invalid = true;
        issue(issues, 'INCOMPLETE_WINDOW', 'a new window started before the prior window reached its bucket count', {
          line: index + 1, instance: parsed.instance, generation: parsed.generation,
        });
      }
      const window = {
        ...parsed,
        source: 'log',
        sequence,
        line: index + 1,
        buckets: [],
        bucketIds: new Set(),
        invalid: false,
        complete: parsed.expectedBuckets === 0,
      };
      windows.push(window);
      openByKey.set(key, window);
      continue;
    }

    const metricMatch = line.match(/DE-STORAGE METRIC\s+(.+)$/);
    if (!metricMatch) continue;
    const context = { line: index + 1 };
    const metric = parseMetricFields(parseFields(metricMatch[1], issues, context), issues, context);
    if (!metric) continue;
    const key = `${metric.instance}|${metric.generation}`;
    const window = openByKey.get(key);
    if (!window || window.complete) {
      issue(issues, 'UNKNOWN_WINDOW_METRIC', 'metric has no open METRIC_WINDOW with matching instance+generation', {
        line: index + 1, instance: metric.instance, generation: metric.generation,
      });
      continue;
    }
    const id = bucketIdentity(metric);
    if (window.bucketIds.has(id)) {
      window.invalid = true;
      issue(issues, 'DUPLICATE_BUCKET', `duplicate bucket ${id} in one report window`, {
        line: index + 1, instance: metric.instance, generation: metric.generation,
      });
      continue;
    }
    window.bucketIds.add(id);
    window.buckets.push(metric);
    if (window.buckets.length === window.expectedBuckets) {
      window.complete = true;
      openByKey.delete(key);
    } else if (window.buckets.length > window.expectedBuckets) {
      window.invalid = true;
      issue(issues, 'BUCKET_COUNT_EXCEEDED', 'metric count exceeded METRIC_WINDOW buckets', {
        line: index + 1, instance: metric.instance, generation: metric.generation,
      });
    }
  }

  for (const window of windows) {
    if (!window.complete && !window.invalid) {
      window.invalid = true;
      issue(issues, 'INCOMPLETE_WINDOW', `expected ${window.expectedBuckets} buckets but observed ${window.buckets.length}`, {
        line: window.line, instance: window.instance, generation: window.generation,
      });
    }
  }
  return windows;
}

function snapshotMetric(bucket, issues, context) {
  if (!bucket || typeof bucket !== 'object' || Array.isArray(bucket)) {
    issue(issues, 'INVALID_SNAPSHOT_BUCKET', 'snapshot bucket must be an object', context);
    return null;
  }
  const metric = {
    instance: context.instance,
    generation: context.generation,
    site: stringToken(bucket.site, 'site', issues, context),
    method: stringToken(bucket.methodName, 'methodName', issues, context),
    group: stringToken(bucket.group, 'group', issues, context),
    reason: stringToken(bucket.reason, 'reason', issues, context),
    calls: integerToken(bucket.attempts, 'attempts', issues, context),
    completed: integerToken(bucket.completions, 'completions', issues, context),
    pages: integerToken(bucket.pageLoads, 'pageLoads', issues, context),
    estimatedCredits: integerToken(bucket.attemptedModelCredits, 'attemptedModelCredits', issues, context),
    writeBytes: integerToken(bucket.writeBytes, 'writeBytes', issues, context),
    returnedBytes: integerToken(bucket.returnedBytes, 'returnedBytes', issues, context),
    missing: integerToken(bucket.missingKeys, 'missingKeys', issues, context),
    incompleteReads: integerToken(bucket.incompleteReads, 'incompleteReads', issues, context),
    failures: integerToken(bucket.failures, 'failures', issues, context),
    exhausted: integerToken(bucket.exhausted, 'exhausted', issues, context),
    knownRetries: integerToken(bucket.knownRetries, 'knownRetries', issues, context),
    lastCode: integerToken(bucket.lastResultCode, 'lastResultCode', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    lastError: integerToken(bucket.lastErrorCode, 'lastErrorCode', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER }),
    elapsedMs: finiteToken(bucket.elapsedMs, 'elapsedMs', issues, context),
    maxElapsedMs: finiteToken(bucket.maxElapsedMs, 'maxElapsedMs', issues, context),
    unverifiedChargeAttempts: integerToken(bucket.unverifiedChargeAttempts, 'unverifiedChargeAttempts', issues, context),
  };
  if (Object.values(metric).some(value => value === null)) return null;
  const issueCount = issues.length;
  validateCounterInvariants(metric, issues, context);
  metric.latencyHistogram = histogramValue(bucket.latency, 'latency', 7, metric.completed, issues, context);
  metric.errorHistogram = histogramValue(bucket.errors, 'errors', 10, metric.failures, issues, context);
  if (issues.length !== issueCount) return null;
  metric.unfinished = Math.max(0, metric.calls - metric.completed);
  return metric;
}

function parseSnapshotObject(snapshot, issues, context = {}) {
  if (!snapshot || typeof snapshot !== 'object' || Array.isArray(snapshot)) {
    issue(issues, 'INVALID_SNAPSHOT', 'snapshot must be an object', context);
    return null;
  }
  const schemaVersion = integerToken(snapshot.schemaVersion, 'schemaVersion', issues, context, { min: 1, max: 999 });
  const model = stringToken(snapshot.model, 'model', issues, context);
  const seconds = finiteToken(snapshot.windowSeconds, 'windowSeconds', issues, context);
  const droppedPages = integerToken(snapshot.droppedPageObservations, 'droppedPageObservations', issues, context);
  const instance = integerToken(snapshot.instanceToken, 'instanceToken', issues, context, { min: Number.MIN_SAFE_INTEGER, max: Number.MAX_SAFE_INTEGER });
  const instanceKnown = booleanToken(snapshot.instanceTokenKnown, 'instanceTokenKnown', issues, context);
  const generation = integerToken(snapshot.generation, 'generation', issues, context);
  const actualBalanceKnown = booleanToken(snapshot.actualPlatformBalanceKnown, 'actualPlatformBalanceKnown', issues, context);
  if (schemaVersion !== null && schemaVersion !== SNAPSHOT_SCHEMA_VERSION) {
    issue(issues, 'UNSUPPORTED_SNAPSHOT_SCHEMA', `expected schemaVersion ${SNAPSHOT_SCHEMA_VERSION}`, context);
  }
  if (!Array.isArray(snapshot.buckets) || snapshot.buckets.length > MAX_BUCKETS_PER_WINDOW) {
    issue(issues, 'INVALID_SNAPSHOT_BUCKETS', `buckets must be an array of at most ${MAX_BUCKETS_PER_WINDOW}`, context);
    return null;
  }
  if ([schemaVersion, model, seconds, droppedPages, instance, instanceKnown, generation, actualBalanceKnown].some(value => value === null)) {
    return null;
  }
  const window = {
    source: 'snapshot', sequence: context.sequence || 1, line: null,
    schemaVersion, model, seconds, droppedPages, instance, instanceKnown, generation, actualBalanceKnown,
    expectedBuckets: snapshot.buckets.length, buckets: [], bucketIds: new Set(), invalid: false, complete: true,
  };
  for (let index = 0; index < snapshot.buckets.length; index += 1) {
    const bucketContext = { ...context, bucket: index, instance, generation };
    const metric = snapshotMetric(snapshot.buckets[index], issues, bucketContext);
    if (!metric) { window.invalid = true; continue; }
    const id = bucketIdentity(metric);
    if (window.bucketIds.has(id)) {
      window.invalid = true;
      issue(issues, 'DUPLICATE_BUCKET', `duplicate bucket ${id} in snapshot`, bucketContext);
      continue;
    }
    window.bucketIds.add(id);
    window.buckets.push(metric);
  }
  if (window.buckets.length !== window.expectedBuckets) window.invalid = true;
  return window;
}

function parseSnapshotJson(text, issues) {
  let value;
  try {
    value = JSON.parse(text);
  } catch (error) {
    issue(issues, 'INVALID_JSON', error.message);
    return [];
  }
  const snapshots = Array.isArray(value) ? value : [value];
  if (snapshots.length > 10000) {
    issue(issues, 'TOO_MANY_SNAPSHOTS', 'snapshot array exceeds 10000 entries');
    return [];
  }
  const windows = [];
  snapshots.forEach((snapshot, index) => {
    const parsed = parseSnapshotObject(snapshot, issues, { snapshot: index, sequence: index + 1 });
    if (parsed) windows.push(parsed);
  });
  return windows;
}

function checkCumulativeCounters(earlier, later, issues) {
  const nextBuckets = new Map(later.buckets.map(bucket => [bucketIdentity(bucket), bucket]));
  const counters = ['calls', 'completed', 'pages', 'estimatedCredits', 'writeBytes', 'returnedBytes',
    'missing', 'failures', 'exhausted', 'knownRetries', 'elapsedMs', 'maxElapsedMs', 'unverifiedChargeAttempts'];
  for (const before of earlier.buckets) {
    const after = nextBuckets.get(bucketIdentity(before));
    const decreased = after && counters.some(key => before[key] !== null && after[key] !== null && after[key] < before[key]);
    const histogramDecreased = after && ['latencyHistogram', 'errorHistogram'].some(key =>
      Array.isArray(before[key]) && Array.isArray(after[key]) && before[key].some((value, index) => after[key][index] < value));
    if (!after || decreased || histogramDecreased) {
      issue(issues, 'COUNTER_REGRESSION', 'a cumulative bucket disappeared or decreased without a generation reset', {
        instance: later.instance, generation: later.generation, earlierSeconds: earlier.seconds,
        laterSeconds: later.seconds, bucket: bucketIdentity(before),
      });
    }
  }
}

function selectWindows(windows, issues) {
  const validComplete = windows.filter(window => window.complete && !window.invalid);
  const known = validComplete.filter(window => window.instanceKnown);
  const unknown = validComplete.filter(window => !window.instanceKnown);
  const selected = [];
  const byKey = new Map();
  const lastSeenByKey = new Map();
  const lastGenerationByInstance = new Map();
  const chronology = new Map();
  for (const window of known) {
    const key = `${window.instance}|${window.generation}`;
    if (!chronology.has(key)) chronology.set(key, []);
    chronology.get(key).push(window);
  }
  for (const history of chronology.values()) {
    history.sort((a, b) => a.seconds - b.seconds || a.sequence - b.sequence);
    for (let index = 1; index < history.length; index += 1) {
      if (history[index].seconds > history[index - 1].seconds) {
        checkCumulativeCounters(history[index - 1], history[index], issues);
      }
    }
  }

  for (const window of known) {
    const key = `${window.instance}|${window.generation}`;
    const lastSeen = lastSeenByKey.get(key);
    if (lastSeen !== undefined && window.seconds < lastSeen) {
      issue(issues, 'OUT_OF_ORDER_WINDOW', 'windowSeconds decreased for the same instance+generation', {
        instance: window.instance, generation: window.generation, seconds: window.seconds,
      });
    }
    lastSeenByKey.set(key, window.seconds);

    const previousGeneration = lastGenerationByInstance.get(window.instance);
    if (previousGeneration !== undefined && window.generation < previousGeneration) {
      issue(issues, 'OUT_OF_ORDER_GENERATION', 'generation decreased for the same instance in input order', {
        instance: window.instance, generation: window.generation,
      });
    }
    lastGenerationByInstance.set(window.instance, Math.max(previousGeneration ?? window.generation, window.generation));

    const current = byKey.get(key);
    if (!current || window.seconds > current.seconds) {
      byKey.set(key, window);
    } else if (window.seconds === current.seconds) {
      if (canonicalBuckets(window.buckets) !== canonicalBuckets(current.buckets)) {
        issue(issues, 'CONFLICTING_REPEAT', 'same instance+generation+windowSeconds has different cumulative buckets', {
          instance: window.instance, generation: window.generation, seconds: window.seconds,
        });
        if (window.sequence > current.sequence) byKey.set(key, window);
      } else {
        issue(issues, 'DUPLICATE_REPORT', 'identical cumulative report was ignored', {
          instance: window.instance, generation: window.generation, seconds: window.seconds,
        });
      }
    }
  }
  selected.push(...byKey.values());
  selected.sort((a, b) => a.instance - b.instance || a.generation - b.generation);

  if (unknown.length > 0) {
    issue(issues, 'UNKNOWN_INSTANCE_SCOPE',
      'instanceTokenKnown=false windows are retained separately and excluded from aggregate totals because repeated reports cannot be safely deduplicated across world instances',
      { count: unknown.length });
  }
  return { selected, unknown };
}

function emptyTotals() {
  return {
    estimatedCredits: 0, calls: 0, completed: 0, unfinished: 0, failures: 0,
    incompleteReads: 0, pages: 0, elapsedMs: 0, maxElapsedMs: 0,
    writeBytes: 0, returnedBytes: 0, missing: 0, exhausted: 0, knownRetries: 0,
    unverifiedChargeAttempts: 0, unverifiedChargeAttemptsKnown: true,
  };
}

function safeAccumulate(target, key, value, issues, context) {
  if (target[key] === null) return;
  const next = target[key] + value;
  if (!Number.isFinite(next) || Math.abs(next) > Number.MAX_SAFE_INTEGER) {
    target[key] = null;
    issue(issues, 'AGGREGATE_OVERFLOW', `${key} aggregate exceeds safe numeric range`, context);
    return;
  }
  target[key] = next;
}

function addMetric(target, metric, issues, context) {
  for (const key of ['estimatedCredits', 'calls', 'completed', 'unfinished', 'failures', 'incompleteReads',
    'pages', 'elapsedMs', 'writeBytes', 'returnedBytes', 'missing', 'exhausted', 'knownRetries']) {
    safeAccumulate(target, key, metric[key], issues, context);
  }
  target.maxElapsedMs = Math.max(target.maxElapsedMs, metric.maxElapsedMs);
  if (metric.unverifiedChargeAttempts === null) {
    target.unverifiedChargeAttemptsKnown = false;
  } else {
    safeAccumulate(target, 'unverifiedChargeAttempts', metric.unverifiedChargeAttempts, issues, context);
  }
}

function summarizeWindows(windows, issues = []) {
  const totals = emptyTotals();
  const bySite = Object.create(null);
  const byGroup = Object.create(null);
  for (const window of windows) {
    for (const metric of window.buckets) {
      if (isActivityMetric(metric)) continue;
      if (!bySite[metric.site]) bySite[metric.site] = emptyTotals();
      if (!byGroup[metric.group]) byGroup[metric.group] = emptyTotals();
      const context = { instance: window.instance, generation: window.generation, site: metric.site, group: metric.group };
      addMetric(totals, metric, issues, { ...context, aggregate: 'total' });
      addMetric(bySite[metric.site], metric, issues, { ...context, aggregate: 'site' });
      addMetric(byGroup[metric.group], metric, issues, { ...context, aggregate: 'group' });
    }
  }
  return { totals, bySite, byGroup };
}

function windowCoverageFlags(window) {
  const flags = [];
  if (window.buckets.every(isActivityMetric)) flags.push('EMPTY_WINDOW');
  if (!(window.seconds > 0)) flags.push('ZERO_DURATION_WINDOW');
  if (window.droppedPages > 0) flags.push('DROPPED_PAGE_OBSERVATIONS');
  if (window.buckets.some(metric => metric.incompleteReads > 0)) flags.push('INCOMPLETE_READS');
  if (window.buckets.some(metric => !isActivityMetric(metric) && metric.unfinished > 0)) flags.push('UNFINISHED_CALLS');
  return flags;
}

function safeCreditRate(credits, seconds, issues, context) {
  if (credits === null || !(seconds > 0)) return null;
  const rate = credits * 60 / seconds;
  if (!Number.isFinite(rate) || Math.abs(rate) > Number.MAX_SAFE_INTEGER) {
    issue(issues, 'RATE_OVERFLOW', 'estimated credit rate exceeds safe numeric range', context);
    return null;
  }
  return rate;
}

function buildScenario(users, selected, issues, unknownCount = 0) {
  if (users === undefined || users === null) return null;
  if (!Number.isSafeInteger(users) || users < 0 || users > 10000000) {
    issue(issues, 'INVALID_USERS', '--users must be an integer from 0 to 10000000');
    return null;
  }
  const windowComparisons = selected.map(window => {
    const summary = summarizeWindows([window], issues);
    const flags = windowCoverageFlags(window);
    const groupComparisons = Object.create(null);
    for (const [group, totals] of Object.entries(summary.byGroup)) {
      const policy = GROUP_BUDGETS[group] || null;
      const groupFlags = [];
      const modelSupported = window.model === CREDIT_MODEL;
      if (!policy) {
        groupFlags.push('UNKNOWN_BUDGET_GROUP');
        issue(issues, 'UNKNOWN_BUDGET_GROUP', `no independent scenario budget is defined for group ${group}`, {
          instance: window.instance, generation: window.generation, group,
        });
      }
      if (!modelSupported) groupFlags.push('UNKNOWN_CREDIT_MODEL');
      const rate = safeCreditRate(totals.estimatedCredits, window.seconds, issues, {
        instance: window.instance, generation: window.generation, group,
      });
      const budget = policy && modelSupported ? policy.base + policy.perUser * users : null;
      groupComparisons[group] = {
        estimatedCredits: totals.estimatedCredits,
        observedEstimatedCreditsPerMinute: rate,
        budgetFormula: policy ? `${policy.base} + ${policy.perUser} * users` : null,
        assumedBudgetCreditsPerMinute: budget,
        differenceCreditsPerMinute: rate !== null && budget !== null ? budget - rate : null,
        modelInterpretationGuaranteed: modelSupported,
        coverageFlags: groupFlags,
      };
    }
    const groupCoverageIncomplete = Object.values(groupComparisons).some(row => row.coverageFlags.length > 0);
    return {
      instance: window.instance,
      generation: window.generation,
      windowSeconds: window.seconds,
      diagnosticTotalEstimatedCredits: summary.totals.estimatedCredits,
      diagnosticTotalScope: 'all groups combined for quantity diagnostics only; no shared budget comparison',
      groupComparisons,
      combinedGroupRateComparison: null,
      observabilityComplete: flags.length === 0 && !groupCoverageIncomplete,
      coverageFlags: flags,
    };
  });
  const benignIssues = new Set(['DUPLICATE_REPORT', 'OUT_OF_ORDER_WINDOW', 'OUT_OF_ORDER_GENERATION']);
  const coverageIncomplete = selected.length === 0 || unknownCount > 0
    || windowComparisons.some(row => !row.observabilityComplete)
    || issues.some(entry => !benignIssues.has(entry.code));
  return {
    scenarioOnly: true,
    users,
    usersMeaning: 'operator-supplied world-wide connected users; not measured by this tool',
    groupBudgetPolicy: GROUP_BUDGETS,
    windowComparisons,
    combinedGroupRateComparison: null,
    combinedGroupRateReason: 'DataStorage operation groups have independent budgets; their rates and remaining budgets are never combined',
    crossWindowRateComparison: null,
    crossWindowRateReason: windowComparisons.length === 0
      ? 'no dedupe-safe complete known-instance window is available'
      : 'instance/generation windows have no proven aligned wall-clock interval; rates are compared only within each window and group',
    coverageIncomplete,
    actualPlatformBalanceKnown: false,
    operationalPassClaimed: false,
    coverage: 'known-instance complete windows only',
  };
}

function compactWindow(window) {
  return {
    source: window.source,
    instance: window.instance,
    instanceKnown: window.instanceKnown,
    generation: window.generation,
    windowSeconds: window.seconds,
    bucketCount: window.buckets.length,
    droppedPageObservations: window.droppedPages,
    model: window.model,
    actualPlatformBalanceKnown: window.actualBalanceKnown,
    coverageFlags: windowCoverageFlags(window),
  };
}

function summarizeLatency(buckets, issues, context) {
  const histogram = Array(7).fill(0);
  const totals = { recordedSamples: 0 };
  let unavailableBucketCount = 0;
  for (const bucket of buckets) {
    if (bucket.latencyHistogram === null) { unavailableBucketCount += 1; continue; }
    for (let i = 0; i < histogram.length; i += 1) {
      safeAccumulate(histogram, i, bucket.latencyHistogram[i], issues, context);
    }
    safeAccumulate(totals, 'recordedSamples', bucket.completed, issues, context);
  }
  const distributionComplete = buckets.length > 0 && unavailableBucketCount === 0 &&
    totals.recordedSamples !== null && histogram.every(count => count !== null);
  let percentileRanges = null;
  if (distributionComplete && totals.recordedSamples > 0) {
    percentileRanges = {};
    for (const percentile of [50, 95, 99]) {
      // Integer nearest-rank selection; never interpolate a precise latency from coarse bins.
      const rank = Number((BigInt(totals.recordedSamples) * BigInt(percentile) + 99n) / 100n);
      let seen = 0;
      for (let i = 0; i < histogram.length; i += 1) {
        seen += histogram[i];
        if (seen < rank) continue;
        percentileRanges[`p${percentile}`] = {
          lowerMs: i === 0 ? 0 : LATENCY_UPPER_MS[i - 1],
          lowerInclusive: i === 0,
          upperMs: LATENCY_UPPER_MS[i],
        };
        break;
      }
    }
  }
  return { histogram, recordedSamples: totals.recordedSamples, unavailableBucketCount,
    distributionComplete, percentileRanges };
}

function latencyForWindow(window, issues) {
  const groups = Object.create(null), sites = Object.create(null);
  for (const bucket of window.buckets) {
    if (isActivityMetric(bucket)) continue;
    (groups[bucket.group] ||= []).push(bucket);
    (sites[bucket.site] ||= []).push(bucket);
  }
  const context = { instance: window.instance, generation: window.generation };
  return { ...context, instanceKnown: window.instanceKnown, windowSeconds: window.seconds,
    scope: 'completed native attempts including failures; not end-to-end request latency',
    exactPercentiles: false, upperBoundInclusive: true,
    byGroup: Object.fromEntries(Object.entries(groups).map(([group, rows]) =>
      [group, summarizeLatency(rows, issues, { ...context, group })])),
    bySite: Object.fromEntries(Object.entries(sites).map(([site, rows]) =>
      [site, summarizeLatency(rows, issues, { ...context, site })])) };
}

function activitiesForWindow(window, issues) {
  return { instance: window.instance, instanceKnown: window.instanceKnown, generation: window.generation,
    windowSeconds: window.seconds,
    scope: 'server activity observations, not native I/O or credits; nested phase durations overlap and must not be added',
    activities: window.buckets.filter(isActivityMetric).map(bucket => ({
      site: bucket.site, reason: bucket.reason, calls: bucket.calls, completed: bucket.completed,
      failures: bucket.failures, unfinished: bucket.unfinished,
      elapsedMs: bucket.elapsedMs, maxElapsedMs: bucket.maxElapsedMs,
      ...summarizeLatency([bucket], issues, { instance: window.instance, generation: window.generation, site: bucket.site }),
    })) };
}

function parseStorageCreditReport(text, options = {}) {
  if (typeof text !== 'string' && !Buffer.isBuffer(text)) throw new TypeError('input must be a string or Buffer');
  const buffer = Buffer.isBuffer(text) ? text : Buffer.from(text, 'utf8');
  if (buffer.length > MAX_INPUT_BYTES) {
    return { ok: false, errors: [{ code: 'INPUT_TOO_LARGE', detail: `input exceeds ${MAX_INPUT_BYTES} bytes` }], warnings: [] };
  }
  const source = buffer.toString('utf8');
  const issues = [];
  const trimmed = source.trim();
  let windows;
  let inputKind;
  if (/DE-STORAGE METRIC(?:_WINDOW)?\s+/.test(source)) {
    inputKind = 'diagnostic-log';
    windows = parseLog(source, issues);
  } else if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    inputKind = 'snapshot-json';
    windows = parseSnapshotJson(trimmed, issues);
  } else {
    inputKind = 'diagnostic-log';
    windows = parseLog(source, issues);
  }
  if (windows.length === 0 && !issues.some(entry => entry.code === 'INVALID_JSON')) {
    issue(issues, 'NO_STORAGE_METRICS', 'no storage metric windows were found');
  }
  const { selected, unknown } = selectWindows(windows, issues);
  for (const window of selected) {
    if (!(window.seconds > 0)) {
      issue(issues, 'ZERO_DURATION_WINDOW', 'no elapsed observation interval is available for a rate comparison', {
        instance: window.instance, generation: window.generation,
      });
    }
    if (window.buckets.every(isActivityMetric)) {
      issue(issues, 'EMPTY_WINDOW', 'complete report has zero buckets; it proves no observed calls for that epoch but not operational coverage', {
        instance: window.instance, generation: window.generation,
      });
    }
    if (window.droppedPages > 0) {
      issue(issues, 'DROPPED_PAGE_OBSERVATIONS', 'page observation contexts were dropped; read-page coverage is incomplete', {
        instance: window.instance, generation: window.generation, count: window.droppedPages,
      });
    }
    if (window.buckets.some(metric => metric.incompleteReads > 0)) {
      issue(issues, 'INCOMPLETE_READS', 'one or more batch reads did not reach a final page', {
        instance: window.instance, generation: window.generation,
      });
    }
    if (window.buckets.some(metric => !isActivityMetric(metric) && metric.unfinished > 0)) {
      issue(issues, 'UNFINISHED_CALLS', 'calls exceed completions in one or more buckets', {
        instance: window.instance, generation: window.generation,
      });
    }
  }
  const aggregate = summarizeWindows(selected, issues);
  const epochTotals = selected.map(window => ({
    instance: window.instance,
    generation: window.generation,
    windowSeconds: window.seconds,
    coverageFlags: windowCoverageFlags(window),
    totals: summarizeWindows([window], issues).totals,
  }));
  const unknownInstanceEpochs = unknown.map(window => {
    const summary = summarizeWindows([window], issues);
    return {
      ...compactWindow(window),
      totals: summary.totals,
      bySite: summary.bySite,
      byGroup: summary.byGroup,
      dedupeSafe: false,
    };
  });
  const scenario = buildScenario(options.users, selected, issues, unknown.length);
  const availableBuckets = [...selected, ...unknown].flatMap(window => window.buckets).filter(bucket => !isActivityMetric(bucket));
  const latencyByEpoch = [...selected, ...unknown].map(window => latencyForWindow(window, issues));
  const activityByEpoch = [...selected, ...unknown].filter(window => window.buckets.some(isActivityMetric))
    .map(window => activitiesForWindow(window, issues));
  const errorCodes = new Set([
    'INPUT_TOO_LARGE', 'INVALID_JSON', 'INVALID_INTEGER', 'INVALID_NUMBER', 'INVALID_BOOLEAN', 'INVALID_TOKEN',
    'INVALID_SNAPSHOT', 'INVALID_SNAPSHOT_BUCKET', 'INVALID_SNAPSHOT_BUCKETS', 'UNSUPPORTED_SNAPSHOT_SCHEMA',
    'INVALID_HISTOGRAM', 'COUNTER_INVARIANT', 'DUPLICATE_BUCKET', 'BUCKET_COUNT_EXCEEDED', 'CONFLICTING_REPEAT',
    'INVALID_USERS', 'TOO_MANY_SNAPSHOTS', 'NO_STORAGE_METRICS', 'DUPLICATE_FIELD', 'AGGREGATE_OVERFLOW',
    'RATE_OVERFLOW', 'COUNTER_REGRESSION',
  ]);
  const errors = issues.filter(entry => errorCodes.has(entry.code));
  const warnings = issues.filter(entry => !errorCodes.has(entry.code));
  if (scenario && errors.length > 0) scenario.coverageIncomplete = true;
  const models = [...new Set(selected.map(window => window.model))];
  if (models.some(model => model !== CREDIT_MODEL)) {
    warnings.push({ code: 'UNKNOWN_CREDIT_MODEL',
      detail: `expected ${CREDIT_MODEL}; observed ${models.join(',')}; credit-model interpretation and budget comparison are not guaranteed` });
  }
  const limitations = [
    'estimatedCredits is the authored attempted-credit model, not a platform balance or billing receipt',
    'failed and unfinished attempts remain inside estimatedCredits; this parser never changes their modeled cost to zero',
    'ReportStorageMetrics log lines do not expose a per-status credit split, so failed/unfinished credit amounts cannot be separated',
    'legacy log output may omit latency histograms and unverifiedChargeAttempts; missing fields remain unknown',
    'latency percentileRanges are nearest-rank bin bounds for completed native attempts, including failures, not exact p95/p99 or end-to-end request times',
    'latency histograms are reported per instance+generation window, never pooled across epochs; an overflow bin has no finite upper bound',
    'Activity/Observation buckets describe account queue, operation, payload collection, login and cache events; they are excluded from every native-I/O count, credit total and budget comparison',
    'LOGIN_TOTAL and ACCOUNT_OPERATION include nested I/O and phases; their durations are not additive, and no client network/render time is measured',
    'instanceTokenKnown=false windows are excluded from aggregate totals because repeated cumulative reports cannot be safely deduplicated across instances',
    'totals sums distinct selected instance+generation epochs; it is an observed cumulative quantity, not a simultaneous per-minute load',
    'multiple windows are never combined into one per-minute rate without a proven aligned wall-clock interval',
    'Get, Set, Delete, ListSorted, List, ListDataStorage and DeleteDataStorage have independent scenario budgets; no combined rate or remaining-budget comparison is produced',
  ];
  return {
    ok: errors.length === 0,
    inputKind,
    schemaVersion: 1,
    model: models.length === 1 ? models[0] : (models.length === 0 ? CREDIT_MODEL : 'MIXED'),
    actualPlatformBalanceKnown: false,
    aggregateScope: 'known-instance latest-complete report per instance+generation',
    totalsScope: 'diagnostic quantity sum across groups and distinct selected epochs; no shared-budget, concurrency or aligned-duration assumption',
    selectedWindows: selected.map(compactWindow),
    unknownInstanceWindows: unknown.map(compactWindow),
    unknownInstanceEpochs,
    epochTotals,
    totals: aggregate.totals,
    bySite: aggregate.bySite,
    byGroup: aggregate.byGroup,
    latencyByEpoch,
    activityByEpoch,
    fieldAvailability: {
      attemptedEstimatedCredits: true,
      calls: true,
      failures: true,
      unfinishedCalls: true,
      pageLoads: true,
      elapsedMs: true,
      unverifiedChargeAttempts: aggregate.totals.unverifiedChargeAttemptsKnown,
      latencyHistogram: availableBuckets.length > 0 && availableBuckets.every(bucket => bucket.latencyHistogram !== null),
      failedAttemptCreditSplit: false,
      unfinishedAttemptCreditSplit: false,
      exactP95P99: false,
    },
    scenario,
    errors,
    warnings,
    observabilityIncomplete: errors.length > 0 || warnings.some(entry => [
      'INCOMPLETE_WINDOW', 'UNKNOWN_WINDOW_METRIC', 'UNKNOWN_INSTANCE_SCOPE', 'EMPTY_WINDOW',
      'DROPPED_PAGE_OBSERVATIONS', 'INCOMPLETE_READS', 'UNFINISHED_CALLS', 'UNKNOWN_BUDGET_GROUP',
      'UNKNOWN_CREDIT_MODEL', 'ZERO_DURATION_WINDOW',
    ].includes(entry.code)),
    limitations,
  };
}

function isPathInside(root, candidate) {
  const relative = path.relative(root, candidate);
  return relative === '' || (!relative.startsWith(`..${path.sep}`) && relative !== '..' && !path.isAbsolute(relative));
}

function resolveScopedInput(inputPath, cwd = process.cwd()) {
  const root = fs.realpathSync(cwd);
  const resolved = path.resolve(root, inputPath);
  if (!isPathInside(root, resolved)) throw new Error('input path must stay within the current working directory');
  const real = fs.realpathSync(resolved);
  if (!isPathInside(root, real)) throw new Error('input path resolves outside the current working directory');
  const stat = fs.statSync(real);
  if (!stat.isFile()) throw new Error('input path must be a regular file');
  if (stat.size > MAX_INPUT_BYTES) throw new Error(`input exceeds ${MAX_INPUT_BYTES} bytes`);
  return real;
}

function parseArgs(argv) {
  let users = null;
  let inputPath = null;
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '-h' || arg === '--help') return { help: true, users: null, inputPath: null };
    if (arg === '--users') {
      if (index + 1 >= argv.length) throw new Error('--users requires an integer argument');
      const raw = argv[++index];
      if (!/^\d+$/.test(raw)) throw new Error('--users requires a non-negative integer');
      users = Number(raw);
      continue;
    }
    if (arg.startsWith('--users=')) {
      const raw = arg.slice('--users='.length);
      if (!/^\d+$/.test(raw)) throw new Error('--users requires a non-negative integer');
      users = Number(raw);
      continue;
    }
    if (arg.startsWith('-')) throw new Error(`unknown option: ${arg}`);
    if (inputPath !== null) throw new Error('only one input file may be provided');
    inputPath = arg;
  }
  return { help: false, users, inputPath };
}

function readBoundedInput(fd, reader = fs) {
  const chunks = [];
  let total = 0;
  while (true) {
    const chunk = Buffer.allocUnsafe(Math.min(65536, MAX_INPUT_BYTES + 1 - total));
    const count = reader.readSync(fd, chunk, 0, chunk.length, null);
    if (count === 0) return Buffer.concat(chunks, total);
    total += count;
    if (total > MAX_INPUT_BYTES) throw new Error(`input exceeds ${MAX_INPUT_BYTES} bytes`);
    chunks.push(chunk.subarray(0, count));
  }
}

function readCliInput(inputPath, cwd = process.cwd()) {
  if (!inputPath) return readBoundedInput(0);
  const fd = fs.openSync(resolveScopedInput(inputPath, cwd), 'r');
  try { return readBoundedInput(fd); }
  finally { fs.closeSync(fd); }
}

function runCli(argv = process.argv.slice(2), io = {}) {
  const stdout = io.stdout || process.stdout;
  const cwd = io.cwd || process.cwd();
  try {
    const args = parseArgs(argv);
    if (args.help) {
      stdout.write(`${HELP}\n`);
      return 0;
    }
    const input = io.input !== undefined ? io.input : readCliInput(args.inputPath, cwd);
    const report = parseStorageCreditReport(input, { users: args.users });
    stdout.write(`${JSON.stringify(report)}\n`);
    return report.ok ? 0 : 1;
  } catch (error) {
    stdout.write(`${JSON.stringify({ ok: false, errors: [{ code: 'CLI_ERROR', detail: error.message }], warnings: [] })}\n`);
    return 1;
  }
}

module.exports = {
  MAX_INPUT_BYTES,
  CREDIT_MODEL,
  parseStorageCreditReport,
  parseSnapshotObject,
  resolveScopedInput,
  parseArgs,
  readBoundedInput,
  runCli,
};

if (require.main === module) process.exitCode = runCli();
