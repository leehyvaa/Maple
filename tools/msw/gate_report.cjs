#!/usr/bin/env node
// Local reporting wrapper around audit_release.cjs. NOT a gate: it adds no rule and no verdict of
// its own, and nothing depends on it. audit_release.cjs stays the single source of truth.
//
// Why it exists: audit_release.cjs runs for over two minutes and prints one large JSON blob. Piping
// that through a PowerShell redirect writes UTF-16/BOM and JSON.parse then fails on the result, which
// has already cost two sessions time. This runs the audit as a child process, reads its stdout
// directly, and prints (1) the metric block with the failure/warning arrays stripped out, so metrics
// can be diffed between steps, and (2) the failure list, optionally filtered.
//
// Usage:
//   node tools/msw/gate_report.cjs                # metrics + every failure
//   node tools/msw/gate_report.cjs MASTER_        # metrics + failures containing "MASTER_"
"use strict";
const { execFileSync } = require("node:child_process");
const path = require("node:path");

const root = path.join(__dirname, "..", "..");
let out = "";
try {
  out = execFileSync(process.execPath, [path.join(__dirname, "audit_release.cjs")], {
    cwd: root, stdio: "pipe", maxBuffer: 256 * 1024 * 1024,
  }).toString("utf8");
} catch (error) {
  // audit_release.cjs exits non-zero whenever ok=false, which is the normal case while failures
  // remain; its stdout is still the full report.
  out = (error.stdout || Buffer.alloc(0)).toString("utf8");
}
const report = JSON.parse(out.replace(/^\uFEFF/, ""));
const metrics = { ...report };
delete metrics.failures;
delete metrics.warnings;
console.log(JSON.stringify(metrics, null, 2));
console.log(`failures=${(report.failures || []).length} warnings=${(report.warnings || []).length}`);
const filter = process.argv[2];
for (const failure of report.failures || []) {
  if (!filter || failure.includes(filter)) console.log("F " + failure);
}
