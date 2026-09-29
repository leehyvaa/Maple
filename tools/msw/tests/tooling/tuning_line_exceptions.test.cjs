"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const inventory = path.resolve(__dirname, "../../inventory/hardcode_inventory.cjs");

function fixture(t, entries, source = "local damage = 137 + 911") {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-tuning-exceptions-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "RootDesk/MyDesk/Combat"), { recursive: true });
  fs.mkdirSync(path.join(root, "tools/msw/fixtures"), { recursive: true });
  fs.writeFileSync(path.join(root, "RootDesk/MyDesk/Combat/Rules.mlua"),
    `@Logic\nscript Rules extends Logic\nmethod integer Calculate()\n${source}\n${source}\nreturn damage\nend\nend\n`);
  fs.writeFileSync(path.join(root, "tools/msw/fixtures/tuning_line_exceptions.json"),
    JSON.stringify({ schema: "tuning-line-exceptions/v1", entries }));
  return root;
}
const entry = () => ({ file: "RootDesk/MyDesk/Combat/Rules.mlua", method: "Calculate", value: "137",
  occurrence: 1, sourceOccurrence: 1, source: "local damage = 137 + 911",
  judgement: "J3", reason: "Synthetic fixed-format coefficient used only by this tooling test",
  registeredAt: "2026-09-29" });
const scan = root => spawnSync(process.execPath, [inventory, `--root=${root}`, "--all"],
  { encoding: "utf8", windowsHide: true });

test("only the exact numeric occurrence is retained; other values and identical later lines remain", t => {
  const result = scan(fixture(t, [entry()]));
  assert.equal(result.status, 0, result.stderr);
  const report = JSON.parse(result.stdout);
  assert.equal(report.summary.registeredExceptionNumberReferences, 1);
  assert.equal(report.summary.tuningNumberCandidates, 3);
  assert.deepEqual(report.exceptionValidation, []);
});

test("a changed line returns to tuning and fails stale registration validation", t => {
  const result = scan(fixture(t, [entry()], "local damage = 138 + 911"));
  assert.equal(result.status, 1);
  const report = JSON.parse(result.stdout);
  assert.equal(report.summary.registeredExceptionNumberReferences, 0);
  assert.equal(report.summary.tuningNumberCandidates, 4);
  assert.equal(report.exceptionValidation[0].code, "TUNING_EXCEPTION_STALE");
});

test("J6-J8 gameplay and operational decisions cannot be registered", t => {
  for (const judgement of ["J6", "J7", "J8"]) {
    const result = scan(fixture(t, [{ ...entry(), judgement }]));
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /TUNING_EXCEPTION_INVALID_ENTRY/);
  }
});

test("duplicate registrations fail rather than enlarging their scope", t => {
  const result = scan(fixture(t, [entry(), entry()]));
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /TUNING_EXCEPTION_DUPLICATE/);
});

test("new files and changed methods do not inherit an exception", t => {
  const root = fixture(t, [entry()]);
  fs.writeFileSync(path.join(root, "RootDesk/MyDesk/Combat/NewRules.mlua"),
    "@Logic\nscript NewRules extends Logic\nmethod integer Calculate()\nlocal damage = 137 + 911\nend\nend\n");
  const result = scan(root);
  assert.equal(result.status, 0);
  assert.equal(JSON.parse(result.stdout).summary.tuningNumberCandidates, 5);
  const changed = scan(fixture(t, [{ ...entry(), method: "OtherMethod" }]));
  assert.equal(changed.status, 1);
  assert.equal(JSON.parse(changed.stdout).summary.tuningNumberCandidates, 4);
});
