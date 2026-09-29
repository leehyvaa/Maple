"use strict";

// Local, single-writer review evidence. Importing this module never runs a check.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const STATUSES = new Set(["PASS_REUSED", "PASS_REUSED_HISTORY", "PASS_NEW", "SKIP_POLICY",
  "PENDING", "FAIL_OPEN", "NEEDS_RECHECK", "BLOCKED", "NOT_RUN"]);
const SUCCESSES = new Set(["PASS_REUSED", "PASS_REUSED_HISTORY", "PASS_NEW"]);
const EXCLUDED_RULES = Object.freeze(["METHOD_LINE_BUDGET", "CLASS_LINE_BUDGET"]);
const sha = value => crypto.createHash("sha256").update(value).digest("hex");

function loadState(filename) {
  if (!filename) return null;
  const absolute = path.resolve(filename);
  const original = fs.readFileSync(absolute, "utf8");
  const value = JSON.parse(original.replace(/^\ufeff/, ""));
  if (value.schemaVersion !== 1 || value.scope !== "INCREMENTAL_REPAIR_NOT_FULL_RELEASE" ||
      !Array.isArray(value.checks)) throw new Error("INVALID_REVIEW_STATE");
  const ids = new Set();
  for (const entry of value.checks) {
    if (!entry || typeof entry.checkId !== "string" || !entry.checkId ||
        !STATUSES.has(entry.status) || ids.has(entry.checkId)) throw new Error("INVALID_REVIEW_ENTRY");
    if (SUCCESSES.has(entry.status) && !entry.previousEvidence &&
        !entry.attempts?.some(a => a.status === "PASS_NEW" && a.exitCode === 0)) {
      throw new Error("SUCCESS_EVIDENCE_REQUIRED: " + entry.checkId);
    }
    ids.add(entry.checkId);
  }
  return { absolute, original, value };
}

function saveState(state) {
  if (!state) return;
  // Refuse to overwrite another writer, even though the ordinary workflow is serial.
  if (fs.readFileSync(state.absolute, "utf8") !== state.original) throw new Error("REVIEW_STATE_CONFLICT");
  const raw = JSON.stringify(state.value, null, 2) + "\n";
  const temporary = state.absolute + "." + crypto.randomUUID() + ".tmp";
  try {
    fs.writeFileSync(temporary, raw, { encoding: "utf8", flag: "wx" });
    fs.renameSync(temporary, state.absolute);
  } finally {
    if (fs.existsSync(temporary)) fs.unlinkSync(temporary);
  }
  state.original = raw;
}

function findReusable(state, checkId, parentId = null) {
  if (!state) return null;
  const exact = state.value.checks.find(e => e.checkId === checkId);
  if (exact && !SUCCESSES.has(exact.status)) return null;
  const found = exact || (parentId && state.value.checks.find(e => e.checkId === parentId));
  return found && SUCCESSES.has(found.status) ? found : null;
}

function reusedResult(entry, checkId) {
  const successfulAttempt = entry.attempts?.filter(a => a.status === "PASS_NEW" && a.exitCode === 0).at(-1);
  return { checkId, status: entry.status === "PASS_REUSED_HISTORY" ? entry.status : "PASS_REUSED",
    reusedFrom: entry.checkId, previousEvidence: successfulAttempt || entry.previousEvidence,
    executedChecks: [], spawnedChildren: [], exitCode: null, elapsedMs: null,
    coverage: "reused evidence only; not a new current-source execution" };
}

function snapshotInputs(root, files) {
  return Object.fromEntries([...new Set(files)].sort().map(file => {
    const absolute = path.resolve(root, file);
    return [file, fs.existsSync(absolute) ? sha(fs.readFileSync(absolute)) : null];
  }));
}

function recordCheck({ state, checkId, kind, root, files = [], contract, contextFingerprint = null, execute }) {
  const prior = state?.value.checks.find(e => e.checkId === checkId);
  if (prior?.status === "BLOCKED" || prior?.status === "SKIP_POLICY") {
    throw new Error("CHECK_NOT_RUNNABLE: " + checkId + ":" + prior.status);
  }
  if (prior?.status === "NEEDS_RECHECK" && !prior.impactReason?.trim()) {
    throw new Error("IMPACT_REASON_REQUIRED: " + checkId);
  }
  const inputs = [...new Set([...files, ...(prior?.inputFiles || [])])];
  const before = snapshotInputs(root, inputs);
  const beforeContext = contextFingerprint ? contextFingerprint() : null;
  const last = prior?.attempts?.at(-1);
  if (prior?.status === "FAIL_OPEN" && last &&
      JSON.stringify(last.inputHashes) === JSON.stringify(before) &&
      (last.contextFingerprint ?? null) === beforeContext &&
      JSON.stringify(last.contract) === JSON.stringify(contract)) {
    throw new Error("UNCHANGED_FAILURE_REQUIRES_REPAIR: " + checkId);
  }
  const startedAt = new Date().toISOString(), started = Date.now();
  let result;
  try { result = execute(); }
  catch (error) { result = { status: "FAIL_OPEN", exitCode: null, stdout: "", stderr: error.stack || String(error) }; }
  const after = snapshotInputs(root, inputs);
  const afterContext = contextFingerprint ? contextFingerprint() : null;
  if (JSON.stringify(before) !== JSON.stringify(after) || beforeContext !== afterContext) {
    result = { ...result, processStatus: result.status, status: "BLOCKED", blocker: "CONCURRENT_EDIT" };
  }
  const attempt = { ...result, startedAt, elapsedMs: Date.now() - started,
    contract, inputHashes: before, afterInputHashes: after,
    contextFingerprint: beforeContext, afterContextFingerprint: afterContext };
  const entry = { ...prior, checkId, kind, status: result.status, inputFiles: inputs,
    inputHashes: after, lastExitCode: result.exitCode, executedCases: result.executedCases ?? null,
    elapsedMs: attempt.elapsedMs, blocker: result.blocker || null };
  if (state) {
    const logs = path.join(path.dirname(state.absolute), "logs");
    fs.mkdirSync(logs, { recursive: true });
    const name = sha(checkId).slice(0, 16) + "-" + crypto.randomUUID();
    for (const stream of ["stdout", "stderr"]) {
      const logPath = path.join(logs, name + "." + stream + ".log");
      fs.writeFileSync(logPath, result[stream] || "", { encoding: "utf8", flag: "wx" });
      attempt[stream + "Path"] = logPath;
      entry[stream + "Path"] = logPath;
      delete attempt[stream];
    }
    entry.attempts = [...(prior?.attempts || []), attempt];
    const index = state.value.checks.findIndex(e => e.checkId === checkId);
    if (index < 0) state.value.checks.push(entry); else state.value.checks[index] = entry;
    saveState(state);
  }
  return { ...result, checkId, elapsedMs: attempt.elapsedMs,
    stdoutPath: entry.stdoutPath || null, stderrPath: entry.stderrPath || null,
    inputCoverage: inputs, snapshotScope: "listed inputs only; no whole-repository snapshot" };
}

function summarizeState(state) {
  if (!state) throw new Error("STATE_REQUIRED");
  const byStatus = Object.fromEntries([...STATUSES].map(s => [s, 0]));
  for (const entry of state.value.checks) byStatus[entry.status]++;
  return { scope: state.value.scope, reportOnly: true, executedChecks: [], spawnedChildren: [],
    totalEntries: state.value.checks.length, byStatus,
    unresolved: state.value.checks.filter(e => ["PENDING", "FAIL_OPEN", "NEEDS_RECHECK", "BLOCKED", "NOT_RUN"].includes(e.status))
      .map(e => ({ checkId: e.checkId, status: e.status, blocker: e.blocker || null })),
    excludedByPolicy: EXCLUDED_RULES, fullReleaseVerified: false };
}

module.exports = { loadState, saveState, findReusable, reusedResult, recordCheck,
  summarizeState, snapshotInputs, SUCCESSES, EXCLUDED_RULES };
