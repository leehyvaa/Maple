"use strict";

const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../..");
for (const file of ["build_priority1_ui_suite.cjs", "build_priority2_ui_suite.cjs"]) {
  const result = spawnSync(process.execPath, [path.join(__dirname, file)], { cwd: root, encoding: "utf8" });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.status !== 0) throw new Error(`official package UI suite failed at ${file}`);
}
console.log(JSON.stringify({ ok: true, priorities: [1, 2] }));
