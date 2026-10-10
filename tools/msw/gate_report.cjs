#!/usr/bin/env node
"use strict";
// Reporting only: opening a report must never launch another audit.
const fs = require("node:fs");
const [input, filter] = process.argv.slice(2);
if (!input || input === "--help") {
  console.log("Usage: node tools/msw/gate_report.cjs <saved-report.json> [failure-filter]");
  console.log("Reads a saved report only. To run an audit explicitly, use audit_release.cjs --code-only or --full.");
} else {
  const report = JSON.parse(fs.readFileSync(input, "utf8").replace(/^\uFEFF/, ""));
  const { failures = [], warnings = [], ...metrics } = report;
  console.log(JSON.stringify(metrics, null, 2));
  console.log("failures=" + failures.length + " warnings=" + warnings.length);
  for (const failure of failures) if (!filter || failure.includes(filter)) console.log("F " + failure);
}
