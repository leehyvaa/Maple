"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyOperatorFilterTouch, FILTER, BUTTONS } = require("../../builders/patch_operator_filter_touch.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";
test("operator filter keeps editable fields and six separated touch targets inside its page", () => {
  const b = UIBuilder.read("ui/OperationsAdminUI.ui");
  const before = structuredClone(b.build());
  applyOperatorFilterTouch(b);
  const after = structuredClone(b.build());
  assert.equal(before.ContentProto.Entities.length, after.ContentProto.Entities.length);
  const changed = new Set([FILTER, ...[...BUTTONS, 'Field', 'Value', 'FieldLabel', 'ValueLabel'].map(x => `${FILTER}/${x}`)].map(x => `/ui/OperationsAdminUI/${x}`));
  for (const e of before.ContentProto.Entities) {
    const actual = after.ContentProto.Entities.find(x => x.id === e.id);
    assert.ok(actual, e.path);
    const stripGeometry = entity => {
      const clone = structuredClone(entity);
      if (changed.has(clone.path)) clone.jsonString['@components'] = clone.jsonString['@components'].filter(c => c['@type'] !== T);
      return clone;
    };
    assert.deepEqual(stripGeometry(actual), stripGeometry(e), e.path);
  }
  const rows = b.listEntities(), row = name => rows.find(e => e.path === `/ui/OperationsAdminUI/${FILTER}/${name}`);
  const rect = name => siblingRect(b, row(name));
  for (const name of [...BUTTONS, 'Field', 'Value']) {
    assert.ok(effectiveRectSize(b, row(name)).every(n => n >= 88), name);
    const r = rect(name);
    assert.ok(r.x[0] >= -684 && r.x[1] <= 684 && r.y[0] >= -150 && r.y[1] <= 150, name);
  }
  const firstRow = ['Field', 'Value', ...BUTTONS.slice(0, 4)];
  for (let i = 1; i < firstRow.length; i++) assert.ok(rect(firstRow[i]).x[0] - rect(firstRow[i - 1]).x[1] >= 16);
  assert.ok(rect('Field').y[0] - rect('ChooseField').y[1] >= 16);
  assert.ok(rect('Apply').y[0] - rect('Clear').y[1] >= 16);
  for (const name of ['Field', 'Value']) assert.ok(rect(name + 'Label').y[0] - rect(name).y[1] >= 16);
  const panel = siblingRect(b, rows.find(e => e.path === `/ui/OperationsAdminUI/${FILTER}`));
  assert.ok(panel.y[0] >= -313 + 16 && panel.y[1] <= 313 - 16);
  applyOperatorFilterTouch(b);
  assert.deepEqual(b.build(), after);
});
