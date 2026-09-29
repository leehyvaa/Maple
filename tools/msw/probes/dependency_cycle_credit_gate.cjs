"use strict";

// Credit gate for the dependency-cycle plan (2026-09-27 section 4.3-3, host side).
//   node tools/msw/probes/dependency_cycle_credit_gate.cjs <phase>
// Runs the connected 13-domain lifecycle probe with sorted host JSON, writes a new evidence file
// under Docs/Operations/ReviewEvidence/2026-09-27/cycle-resolution/, and compares every FunctionGroup
// total, per-phase count, and logical/public/claim digest with the P0 summary. Any difference fails:
// the plan's target is a credit change of exactly zero (increase and decrease are both reported).

const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "..", "..", "..");
const phase = process.argv[2];
if (!/^P\d[\w-]*$/.test(phase || "")) { console.error("usage: dependency_cycle_credit_gate.cjs <phase e.g. P1>"); process.exit(2); }
const dir = path.join(root, "Docs/Operations/ReviewEvidence/2026-09-27/cycle-resolution");
const output = path.join(dir, `credit_full_flow_${phase}.json`);
if (fs.existsSync(output)) fs.rmSync(output);
const run = spawnSync(process.env.PYTHON || "python", ["-B", "tools/msw/probes/credit_full_flow_probe.py", "--actual-lifecycle",
  "--sorted-host-json", "--output", path.relative(root, output)], { cwd: root, encoding: "utf8", maxBuffer: 1 << 26 });
if (run.status !== 0) { console.error(run.stdout.slice(-2000), run.stderr.slice(-4000)); process.exit(1); }
const report = JSON.parse(fs.readFileSync(output, "utf8"));
const baseline = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/fixtures/dependency_cycle_credit_P0.json"), "utf8"));
const keys = ["totals", "cycleOnlyTotals", "commonCosts", "branchCosts", "byPhase", "logicalSha256", "publicRepliesSha256", "claimPayloadRawSha256", "commandCount"];
const differences = [];
for (const side of ["before", "after"]) {
  const current = report.comparisons[0][side];
  for (const key of keys) {
    if (JSON.stringify(current[key]) !== JSON.stringify(baseline[side][key])) {
      differences.push({ side, key, baseline: baseline[side][key], current: current[key] });
    }
  }
}
if (JSON.stringify(report.common.firstLogin.storage) !== JSON.stringify(baseline.firstLoginStorage)) {
  differences.push({ side: "common", key: "firstLogin.storage", baseline: baseline.firstLoginStorage, current: report.common.firstLogin.storage });
}
const verdict = { phase, output: path.relative(root, output).replaceAll("\\", "/"), identical: differences.length === 0,
  totals: report.comparisons[0].before.totals, differences };
console.log(JSON.stringify(verdict, null, 1));
fs.rmSync(output);
if (differences.length) process.exitCode = 1;
