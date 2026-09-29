"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { tuningFileWarnings } = require("../../lib/tuning_file_ratchet.cjs");

function workspace(t, files = { "RootDesk/MyDesk/Old.mlua": 4 }) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-tuning-ratchet-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "RootDesk/MyDesk"), { recursive: true });
  fs.mkdirSync(path.join(root, "tools/msw/fixtures"), { recursive: true });
  fs.writeFileSync(path.join(root, "tools/msw/fixtures/tuning_file_baseline.json"),
    JSON.stringify({ schema: "tuning-file-baseline/v1", files }));
  return root;
}

test("a new file warns even while the total candidate count decreases", t => {
  const root = workspace(t);
  fs.writeFileSync(path.join(root, "RootDesk/MyDesk/Old.mlua"),
    "@Logic\nscript Old extends Logic\nmethod integer Cost()\nreturn 0\nend\nend\n");
  fs.writeFileSync(path.join(root, "RootDesk/MyDesk/New.mlua"),
    "@Logic\nscript New extends Logic\nmethod integer Cost()\nlocal price = 1234\nreturn price\nend\nend\n");
  const script = path.resolve(__dirname, "../../inventory/hardcode_inventory.cjs");
  const child = spawnSync(process.execPath, [script, `--root=${root}`, "--summary"],
    { encoding: "utf8", windowsHide: true });
  assert.equal(child.status, 0, child.stderr); // Warning only, no relaxed global gate.
  const report = JSON.parse(child.stdout);
  assert.equal(report.summary.tuningNumberCandidates, 1);
  assert.deepEqual(report.fileWarnings, [{ code: "TUNING_FILE_REGRESSION", severity: "warning",
    file: "RootDesk/MyDesk/New.mlua", actual: 1, baseline: 0, added: 1 }]);
});

test("increases warn independently; equal and decreased files do not", t => {
  const root = workspace(t, { "RootDesk/MyDesk/A.mlua": 2, "RootDesk/MyDesk/B.mlua": 4 });
  const warnings = tuningFileWarnings(root, [
    { file: "RootDesk/MyDesk/A.mlua", tuningNumberCount: 3 },
    { file: "RootDesk/MyDesk/B.mlua", tuningNumberCount: 1 },
    { file: "RootDesk/MyDesk/Empty.mlua", tuningNumberCount: 0 }]);
  assert.equal(warnings.length, 1);
  assert.equal(warnings[0].added, 1);
  assert.equal(warnings[0].baseline, 2);
});

test("invalid baselines cannot silently disable per-file warnings", t => {
  assert.throws(() => tuningFileWarnings(workspace(t, { "RootDesk/MyDesk/A.mlua": -1 }), []),
    /TUNING_FILE_BASELINE_INVALID_ENTRY/);
});
