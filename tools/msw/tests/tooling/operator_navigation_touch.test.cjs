"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyNavigationTouch, WINDOW, NAV, TARGETS } = require("../../builders/patch_operator_navigation_touch.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";
test("operator navigation expands touch height with twenty-unit gaps and unchanged actions", () => {
  const b = UIBuilder.read("ui/OperationsAdminUI.ui");
  for (const name of TARGETS) {
    const path = `${WINDOW}/${name}`;
    b.patch(path, { rect_size: [b.getComponent(path, T).RectSize.x, name === "BackButton" ? 64 : 84] });
  }
  const expected = structuredClone(b.build());
  for (const name of TARGETS) {
    const row = expected.ContentProto.Entities.find(e => e.path === `/ui/OperationsAdminUI/${WINDOW}/${name}`);
    const transform = row.jsonString["@components"].find(c => c["@type"] === T);
    const delta = 88 - transform.RectSize.y;
    transform.RectSize.y = 88;
    transform.OffsetMin.y -= transform.Pivot.y * delta;
    transform.OffsetMax.y += (1 - transform.Pivot.y) * delta;
  }
  applyNavigationTouch(b);
  assert.deepEqual(b.build(), expected);
  const rows = b.listEntities();
  for (const name of TARGETS) {
    const row = rows.find(e => e.path === `/ui/OperationsAdminUI/${WINDOW}/${name}`);
    assert.ok(effectiveRectSize(b, row).every(n => n >= 88));
  }
  for (let index = 1; index < NAV.length; index++) {
    const prev = rows.find(e => e.name === NAV[index - 1]);
    const next = rows.find(e => e.name === NAV[index]);
    assert.equal(siblingRect(b, prev).y[0] - siblingRect(b, next).y[1], 20);
  }
  applyNavigationTouch(b);
  assert.deepEqual(b.build(), expected);
});
