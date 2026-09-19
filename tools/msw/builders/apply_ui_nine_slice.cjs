"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { inspect, applyPolicy } = require("./lib/ui_nine_slice_policy.cjs");
const root = path.resolve(__dirname, "../../..");
const write = process.argv.includes("--write");
const report = { files: 0, surfaces: 0, changed: [], violations: [] };
for (const file of fs.readdirSync(path.join(root, "ui")).filter(x => x.endsWith(".ui"))) {
  const filename = path.join(root, "ui", file);
  const builder = UIBuilder.read(filename);
  report.files++;
  report.surfaces += inspect(builder).filter(x => x.role === "surface").length;
  const pending = inspect(builder).filter(x => x.needsSlice || x.needsCompact);
  if (write && pending.length) {
    applyPolicy(builder);
    builder.write(filename);
    report.changed.push(...pending);
  }
  report.violations.push(...inspect(builder).filter(x => x.needsSlice || x.needsCompact));
}
console.log(JSON.stringify(report, null, 2));
if (report.violations.length) process.exitCode = 1;
