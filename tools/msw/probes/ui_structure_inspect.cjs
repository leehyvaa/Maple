"use strict";
// Per-file UI structure inspection (not a release gate): node tools/msw/probes/ui_structure_inspect.cjs --ui <file.ui>
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../builders/lib/project_ui_builder.cjs");
const { inspectUiStructure, countObservations } = require("../lib/ui_structure_review.cjs");
const args = process.argv.slice(2);
if (args.length !== 2 || args[0] !== "--ui" || path.basename(args[1]) !== args[1] || !args[1].endsWith(".ui")) {
  throw new Error("Use --ui <exact-file.ui>; no implicit whole-project audit.");
}
const root = path.resolve(__dirname, "../../..");
const policy = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/audit_baseline.json"), "utf8"));
const result = inspectUiStructure(UIBuilder.read(path.join(root, "ui", args[1])), args[1]);
result.countObservation = countObservations(args[1], result.entities, policy.uiReviewPolicy?.countReviewReferences);
console.log(JSON.stringify(result, null, 2));
process.exitCode = result.ok ? 0 : 1;
