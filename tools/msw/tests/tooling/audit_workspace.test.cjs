"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { findOrphanCodeblocks } = require("../../lib/audit_workspace.cjs");

test("orphan audit ignores tooling copies without hiding authored or sibling paths", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-workspace-audit-"));
  try {
    const valid = ["RootDesk/MyDesk/Valid.codeblock", ".builder-work/copy/RootDesk/MyDesk/Copy.codeblock",
      ".git/copied.codeblock", ".builder-work/old/Copy.codeblock"];
    const invalid = ["Global/Invalid.codeblock", "stray.codeblock", "RootDesk-backup/Invalid.codeblock",
      ".unexpected/Hidden.codeblock", "Assets/.builder-work/Invalid.codeblock"];
    for (const relative of [...valid, ...invalid]) {
      const target = path.join(root, relative);
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, "{}", "utf8");
    }
    const actual = findOrphanCodeblocks(root).map(file => path.relative(root, file).replaceAll("\\", "/")).sort();
    assert.deepEqual(actual, invalid.sort());
    // A similarly prefixed directory must not be accepted by the RootDesk boundary.
    assert.ok(actual.includes("RootDesk-backup/Invalid.codeblock"));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("orphan audit preserves real I/O failures", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-workspace-audit-"));
  try {
    assert.throws(() => findOrphanCodeblocks(path.join(root, "missing")), { code: "ENOENT" });
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("class-role generator check preserves struct rows and never writes", () => {
  const repoRoot = path.resolve(__dirname, "../../../..");
  const rolesPath = path.join(repoRoot, "tools/msw/class_roles.csv");
  const generatorPath = path.join(repoRoot, "tools/msw/builders/generate_class_roles.cjs");
  const before = fs.readFileSync(rolesPath);
  const run = spawnSync(process.execPath, [generatorPath, "--check"], {
    cwd: repoRoot,
    encoding: "utf8",
  });
  assert.equal(run.status, 0, run.stdout || run.stderr);
  const report = JSON.parse(run.stdout);
  assert.deepEqual(report.removedFromTree, []);
  for (const name of ["PriorityQueue", "ScrollItem", "UICheckBoxStyleStruct", "UIRadioButtonStyleStruct",
    "UISwitchStyleStruct", "UIToggleStyleStruct"]) {
    assert.equal(report.removedFromTree.includes(name), false, `${name} must remain an authored role row`);
  }
  assert.deepEqual(fs.readFileSync(rolesPath), before, "--check must be read-only");
});
