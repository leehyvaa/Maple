"use strict";

// Run the authored builder in an isolated workspace, never against the live UI.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { readCsv, serializeCsv } = require("../../builders/dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../../..");
const UI = "ui/OperationsAdminUI.ui";
const BINDINGS = "RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv";
const WINDOW = "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window";
const LABELS = Array.from({ length: 7 }, (_, i) => `${WINDOW}/Content/Editor/Label${i}`);

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "operations-admin-builder-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  for (const file of [UI, BINDINGS]) {
    fs.mkdirSync(path.dirname(path.join(root, file)), { recursive: true });
    fs.copyFileSync(path.join(ROOT, file), path.join(root, file));
  }
  return root;
}

function runBuilder(root, labelsOnly = false) {
  const result = spawnSync(process.execPath,
    [path.join(ROOT, "tools/msw/builders/patch_operations_admin_ui.cjs"),
      ...(labelsOnly ? ["--dynamic-labels-only"] : [])],
    { cwd: root, encoding: "utf8", timeout: 30000, windowsHide: true });
  assert.equal(result.status, 0, result.stdout + result.stderr + String(result.error || ""));
}

function textComponent(builder, entityPath) {
  const entity = builder.find(entityPath);
  assert.ok(entity, `Missing entity: ${entityPath}`);
  const component = entity.jsonString["@components"].find(
    value => value["@type"] === "MOD.Core.TextGUIRendererComponent");
  assert.ok(component, `Missing text component: ${entityPath}`);
  return component;
}

for (const labelsOnly of [false, true]) {
test(`dynamic operations labels have no locale binding (${labelsOnly ? "targeted" : "full"} builder)`, t => {
  const root = fixture(t);
  const originalTitle = textComponent(UIBuilder.read(path.join(root, UI)), `${WINDOW}/QuickTitle`);
  const bindingPath = path.join(root, BINDINGS);
  const table = readCsv(bindingPath);
  const existing = table.rows.filter(row => !LABELS.includes(row.uiPath));
  fs.writeFileSync(bindingPath, serializeCsv(table.headers, [
    ...existing, ...LABELS.map(uiPath => ({ uiPath, localeKey: "ui.p2.admin2.blank" })),
  ]));
  runBuilder(root, labelsOnly);
  const builder = UIBuilder.read(path.join(root, UI));
  const rows = readCsv(bindingPath).rows;
  for (const entityPath of LABELS) {
    const component = textComponent(builder, entityPath);
    assert.equal(component.Text, "", entityPath);
    assert.equal(component.IsLocalizationKey, false, entityPath);
    assert.ok(!rows.some(row => row.uiPath === entityPath), entityPath);
  }
  const title = textComponent(builder, `${WINDOW}/QuickTitle`);
  assert.equal(title.Text, "ui.p2.admin2.quick");
  // Static copy is translated through LocalizedUIBindingData; keep the authored flag.
  assert.equal(title.IsLocalizationKey, originalTitle.IsLocalizationKey);
  assert.ok(rows.some(row => row.uiPath === `${WINDOW}/QuickTitle`
    && row.localeKey === "ui.p2.admin2.quick"));
});
}

test("operations builder preserves entity identity and changes only blank label text", t => {
  const root = fixture(t);
  const before = UIBuilder.read(path.join(root, UI));
  // This correction does not own layout, IDs, buttons, inputs or component metadata.
  for (const entityPath of LABELS) textComponent(before, entityPath).Text = "";
  runBuilder(root, true);
  const after = UIBuilder.read(path.join(root, UI));
  assert.deepEqual(after.entities, before.entities);
  const first = [UI, BINDINGS].map(file => fs.readFileSync(path.join(root, file)));
  runBuilder(root, true);
  for (const [i, file] of [UI, BINDINGS].entries()) {
    assert.deepEqual(fs.readFileSync(path.join(root, file)), first[i], `${file}: second run drift`);
  }
});

test("full operations rebuild preserves entity IDs and is byte-idempotent", t => {
  const root = fixture(t);
  const identities = builder => builder.entities.map(({id, path}) => ({id, path}));
  const before = identities(UIBuilder.read(path.join(root, UI)));
  runBuilder(root);
  assert.deepEqual(identities(UIBuilder.read(path.join(root, UI))), before);
  const first = [UI, BINDINGS].map(file => fs.readFileSync(path.join(root, file)));
  runBuilder(root);
  for (const [i, file] of [UI, BINDINGS].entries()) {
    assert.deepEqual(fs.readFileSync(path.join(root, file)), first[i], `${file}: second run drift`);
  }
});
