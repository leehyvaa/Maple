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
  const window = "ScreenRoot/SafeArea/Window";
  assert.ok(builder.find(window + "/PageHost/GridPage/Row5/Code"));
  assert.equal(builder.find(window + "/ConfirmPopup/ConfirmButton").id, "adf788f2-8662-41a3-a5b1-71eb6de25ec0");
  assert.equal(builder.find(window + "/ConfirmPopup/CancelButton").id, "6efda2ff-a097-498e-b5e1-dedb66332ba9");
  assert.ok(builder.find(window + "/Content/Editor/TemplatePicker"));
  assert.equal(builder.find(window + "/WarehouseHeader").jsonString.enable, false);
  const row5 = builder.getComponent(window + "/PageHost/GridPage/Row5", "MOD.Core.UITransformComponent");
  assert.ok(row5.anchoredPosition.y - row5.RectSize.y / 2 > -245, "last row collides with pagination");
  const input = builder.getComponent(window + "/Content/Editor/KeyInput", "MOD.Core.SpriteGUIRendererComponent");
  assert.equal(input.ImageRUID.DataId, "f58fab7d5f6f405ea7616f322b3043aa");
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

test("workspace event bindings resolve to real clickable controls", () => {
  const builder = UIBuilder.read(path.join(ROOT, UI));
  const script = fs.readFileSync(path.join(ROOT,
    "RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua"), "utf8");
  const actions = script.match(/local actions = \{([\s\S]*?)\}/)[1];
  const controls = [...actions.matchAll(/"([^"]+)"/g)].map(m => m[1]);
  controls.push(...Array.from({ length: 5 }, (_, i) => `CategoryBar/Item${i + 1}`),
    ...Array.from({ length: 10 }, (_, i) => `PageHost/GridPage/Section${i}`),
    ...Array.from({ length: 5 }, (_, i) => `PageHost/GridPage/Row${i + 1}`),
    "Content/Editor/TemplatePicker", "PageHost/ActionPage/TemplatePicker");
  for (const name of controls) {
    const target = "ScreenRoot/SafeArea/Window/" + name;
    assert.ok(builder.find(target), `missing wired control: ${name}`);
    assert.ok(builder.hasComponent(target, "MOD.Core.ButtonComponent"), name);
    assert.equal(builder.getComponent(target, "MOD.Core.SpriteGUIRendererComponent").RaycastTarget, true, name);
  }
});

test("export and filter controls fit their panels without overlapping", () => {
  const builder = UIBuilder.read(path.join(ROOT, UI));
  const base = "ScreenRoot/SafeArea/Window/PageHost/";
  for (const parent of ["ExportPage", "GridPage/FilterEditor"]) {
    const panel = builder.getComponent(base + parent, "MOD.Core.UITransformComponent");
    const prefix = `/ui/OperationsAdminUI/${base}${parent}/`;
    const children = builder.listEntities().filter(e => e.path.startsWith(prefix) && !e.path.slice(prefix.length).includes("/"));
    for (const child of children) {
      const [x, y] = child.pos, [w, h] = child.size;
      assert.ok(Math.abs(x) + w / 2 <= panel.RectSize.x / 2, child.path + " horizontal overflow");
      assert.ok(Math.abs(y) + h / 2 <= panel.RectSize.y / 2, child.path + " vertical overflow");
      for (const other of children) {
        if (child.path >= other.path) continue;
        const overlap = Math.abs(x - other.pos[0]) < (w + other.size[0]) / 2 &&
          Math.abs(y - other.pos[1]) < (h + other.size[1]) / 2;
        assert.equal(overlap, false, `${child.path} overlaps ${other.path}`);
      }
    }
  }
  const input = builder.getComponent(base + "ExportPage/Data", "MOD.Core.TextGUIRendererInputComponent");
  assert.ok(input.CharacterLimit >= 10000, "UTF8_HEX export part must fit without truncation");
  assert.equal(input.LineType, 2);
});
