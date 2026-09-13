"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { test } = require("node:test");
const { findOrphanCodeblocks } = require("../../lib/audit_workspace.cjs");

test("orphan audit ignores tooling copies without hiding authored or sibling paths", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-workspace-audit-"));
  try {
    const valid = ["RootDesk/MyDesk/Valid.codeblock", ".builder-work/copy/RootDesk/MyDesk/Copy.codeblock",
      ".git/copied.codeblock", ".ai-bridge/old/Copy.codeblock"];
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
