#!/usr/bin/env node
"use strict";

// Log tier inventory (plan step 18 / A-10). Prints the classifier output and, with --write, saves
// the artifact the plan asks to keep (§2.2-1: "leave the classification result itself as an
// artifact"), so the next session can diff coverage instead of re-judging 1,400 call sites.
//
//   node tools/msw/inventory/log_tier_inventory.cjs --summary
//   node tools/msw/inventory/log_tier_inventory.cjs --tier=HOTPATH --unguarded
//   node tools/msw/inventory/log_tier_inventory.cjs --file=ManualExplorationNodeDomainLogic
//   node tools/msw/inventory/log_tier_inventory.cjs --write

const fs = require("node:fs");
const path = require("node:path");
const { runLogTierAudit } = require("../lib/audit_log_tier.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const ARTIFACT = path.join(ROOT, "tools", "msw", "fixtures", "log_tier_inventory.json");

function argumentValue(prefix) {
  const argument = process.argv.find((value) => value.startsWith(`${prefix}=`));
  return argument ? argument.slice(prefix.length + 1) : "";
}

const report = runLogTierAudit(ROOT);
const tierFilter = argumentValue("--tier");
const fileFilter = argumentValue("--file");
const unguardedOnly = process.argv.includes("--unguarded");

let sites = report.sites;
if (tierFilter !== "") sites = sites.filter((site) => site.tier === tierFilter.toUpperCase());
if (fileFilter !== "") sites = sites.filter((site) => site.file.includes(fileFilter));
if (unguardedOnly) sites = sites.filter((site) => !site.guarded);

if (process.argv.includes("--write")) {
  const byFile = new Map();
  for (const site of report.sites) {
    if (!byFile.has(site.file)) byFile.set(site.file, []);
    byFile.get(site.file).push({
      line: site.line,
      method: site.method,
      tier: site.tier,
      severity: site.severity,
      concatenates: site.concatenates,
      inLoop: site.inLoop,
      hotReachable: site.hotReachable,
      guarded: site.guarded,
    });
  }
  const payload = {
    generatedBy: "tools/msw/inventory/log_tier_inventory.cjs",
    plan: "League_Structure_Remaining_Work_Plan_20260827.md step 18 (A-10)",
    metrics: report.metrics,
    warnings: report.warnings,
    files: [...byFile.entries()]
      .sort((left, right) => left[0].localeCompare(right[0]))
      .map(([file, entries]) => ({ file, sites: entries })),
  };
  fs.writeFileSync(ARTIFACT, `${JSON.stringify(payload, null, 2)}\n`, "utf8");
  console.log(`wrote ${path.relative(ROOT, ARTIFACT).split(path.sep).join("/")}`);
}

if (process.argv.includes("--summary")) {
  console.log(JSON.stringify({ metrics: report.metrics, warningCount: report.warnings.length }, null, 2));
} else if (tierFilter !== "" || fileFilter !== "" || unguardedOnly) {
  for (const site of sites) {
    console.log(
      `${site.tier}\t${site.guarded ? "guarded" : "bare"}\t${site.file}:${site.line}\t${site.method}\t${site.source}`
    );
  }
  console.log(`count=${sites.length}`);
} else if (!process.argv.includes("--write")) {
  console.log(JSON.stringify(report, null, 2));
}
