"use strict";

const fs = require("node:fs");
const path = require("node:path");
const select = require("./lib/audit_release_select.cjs");

const statePath = process.argv[2];
const maxRuns = Number(process.argv[3] || 25);
if (!statePath) throw new Error("state path required");

const historyPath = path.join(process.env.TEMP || process.env.TMP || "", "de-live-content-20260924", "audit-release.log");
const buffer = fs.readFileSync(historyPath);
const historyText = buffer[0] === 0xff && buffer[1] === 0xfe
  ? buffer.subarray(2).toString("utf16le")
  : buffer.toString("utf8").replace(/^\ufeff/, "");
const history = JSON.parse(historyText);
const stateText = fs.readFileSync(statePath, "utf8").replace(/^\ufeff/, "");
const ids = new Set(JSON.parse(stateText).checks.map(entry => entry.checkId));
let ran = 0;

for (const failure of history.failures || []) {
  const normalized = select.normalizeHistoricalFailure(failure);
  if (!normalized) continue;
  const id = select.checkId(normalized.rule, normalized.subject);
  if (ids.has(id)) continue;
  const result = select.main([
    "--check", normalized.rule,
    "--subject", normalized.subject,
    "--state", statePath,
  ], { rootDir: process.cwd() });
  process.stdout.write(`${result.status} ${id}\n`);
  ran += 1;
  if (!["PASS_NEW", "PASS_REUSED", "PASS_REUSED_HISTORY", "SKIP_POLICY"].includes(result.status)) {
    process.exitCode = result.status === "FAIL_OPEN" ? 1 : 2;
    break;
  }
  ids.add(id);
  if (ran >= maxRuns) break;
}

process.stdout.write(`RAN=${ran}\n`);
