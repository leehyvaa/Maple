"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../../..");

test("host execution evidence cannot satisfy the Maker gate", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "de-combat-backend-"));
  try {
    const log = "DE-COMBAT-FIXTURE EXECUTION backend=host-lua54\n"
      + fs.readFileSync(path.join(root, "tools/msw/fixtures/combat_determinism_runtime.log"), "utf8");
    const file = path.join(dir, "host.log");
    fs.writeFileSync(file, log);
    const run = spawnSync(process.execPath,
      ["tools/msw/combat_regression.cjs", "--runtime-log", file],
      { cwd: root, encoding: "utf8", maxBuffer: 1024 * 1024 });
    assert.equal(run.status, 1);
    const report = JSON.parse(run.stdout);
    assert.equal(report.executionBackend, "maker");
    assert(report.failures.includes("RUNTIME_EXECUTION_BACKEND_MISMATCH"));
  } finally {
    const resolved = fs.realpathSync(dir);
    assert.equal(path.dirname(resolved), fs.realpathSync(os.tmpdir()));
    assert(path.basename(resolved).startsWith("de-combat-backend-"));
    fs.rmSync(resolved, { recursive: true, force: true });
  }
});
