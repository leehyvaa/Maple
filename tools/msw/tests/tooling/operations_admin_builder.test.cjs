"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../../../..");
const UI = "ui/OperationsAdminUI.ui";

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "operations-admin-builder-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.dirname(path.join(root, UI)), { recursive: true });
  fs.copyFileSync(path.join(ROOT, UI), path.join(root, UI));
  return root;
}

function runBuilder(root, script = "patch_operations_admin_ui.cjs") {
  const result = spawnSync(process.execPath, [path.join(ROOT, "tools/msw/builders", script)],
    { cwd: root, encoding: "utf8", timeout: 30000, windowsHide: true });
  assert.equal(result.status, 0, result.stdout + result.stderr + String(result.error || ""));
}

test("operator workspace keeps one active page and is idempotent", t => {
  const root = fixture(t);
  runBuilder(root);
  const builder = UIBuilder.read(path.join(root, UI));
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/PageHost/GridPage").jsonString.enable, true);
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/PageHost/ActionPage").jsonString.enable, false);
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/PageHost/ResultPage").jsonString.enable, false);
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/Content").jsonString.enable, false);
  assert.ok(builder.find("ScreenRoot/SafeArea/Window/PageHost/GridPage/Row1/Code"));
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/PageHost/GridPage/Row1").jsonString.enable !== false, true);
  const first = fs.readFileSync(path.join(root, UI));
  runBuilder(root);
  assert.deepEqual(fs.readFileSync(path.join(root, UI)), first);
});

test("retired account and table patches delegate to the workspace builder", t => {
  const root = fixture(t);
  runBuilder(root, "patch_operator_player_table_ui.cjs");
  const builder = UIBuilder.read(path.join(root, UI));
  assert.equal(builder.find("ScreenRoot/SafeArea/Window/Content").jsonString.enable, false);
  assert.ok(builder.find("ScreenRoot/SafeArea/Window/PageHost"));
});
