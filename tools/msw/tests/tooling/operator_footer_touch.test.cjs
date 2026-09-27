"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyOperatorFooterTouch, W, GROUPS, TARGETS } = require("../../builders/patch_operator_footer_touch.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";
test("operator footer targets grow within their parents without changing operations", () => {
  const b = UIBuilder.read("ui/OperationsAdminUI.ui");
  for (const p of TARGETS) b.patch(p, { rect_size: [b.getComponent(p, T).RectSize.x, 60] });
  const expected = structuredClone(b.build());
  for (const p of TARGETS) {
    const e = expected.ContentProto.Entities.find(e => e.path === `/ui/OperationsAdminUI/${p}`);
    const t = e.jsonString["@components"].find(c => c["@type"] === T);
    t.RectSize.y = 88;
    t.OffsetMin.y -= t.Pivot.y * 28;
    t.OffsetMax.y += (1 - t.Pivot.y) * 28;
  }
  applyOperatorFooterTouch(b);
  assert.deepEqual(b.build(), expected);
  const rows = b.listEntities();
  const row = p => rows.find(e => e.path === `/ui/OperationsAdminUI/${p}`);
  for (const p of TARGETS) {
    const bounds = siblingRect(b, row(p));
    const parent = b.getComponent(p.slice(0, p.lastIndexOf('/')), T);
    assert.ok(effectiveRectSize(b, row(p)).every(n => n >= 88), p);
    assert.ok(bounds.y[0] >= -parent.RectSize.y * parent.Pivot.y + 16, p);
  }
  for (const [parent, names] of GROUPS) {
    for (let i = 1; i < names.length; i++) {
      const a = siblingRect(b, row(`${W}/${parent}/${names[i - 1]}`));
      const z = siblingRect(b, row(`${W}/${parent}/${names[i]}`));
      assert.ok(z.x[0] - a.x[1] >= 16, names.join('/'));
    }
  }
  for (const [body, action] of [
    ['ConfirmPopup/Message', 'ConfirmPopup/ConfirmButton'],
    ['PageHost/ActionPage/ErrorText', 'PageHost/ActionPage/CommitButton'],
    ['PageHost/ExportPage/Data', 'PageHost/ExportPage/Next'],
    ['PageHost/ResultPage/Body', 'PageHost/ResultPage/StatusButton'],
  ]) {
    assert.ok(siblingRect(b, row(`${W}/${body}`)).y[0] - siblingRect(b, row(`${W}/${action}`)).y[1] >= 16);
  }
  applyOperatorFooterTouch(b);
  assert.deepEqual(b.build(), expected);
});
