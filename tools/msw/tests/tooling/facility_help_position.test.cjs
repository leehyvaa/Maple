"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { patchHelpButton } = require("../../builders/patch_help_button_positions.cjs");
const { auditDismissControl, effectiveRectSize } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";

test("facility help reserves home space and stays sixteen units after navigation", () => {
  const b = UIBuilder.read("ui/FacilityManagementUI.ui");
  const w = "ScreenRoot/Window", help = `${w}/ContextHelpButton`, home = `${w}/DismissHomeButton`;
  const close = `${w}/CloseButton`;
  const c = b.getComponent(close, T);
  b.patch(help, { anchor: "top-left", pos: [c.anchoredPosition.x, c.anchoredPosition.y] });
  const closeRow = b.listEntities().find(e => e.path.endsWith("/Window/CloseButton"));
  assert.ok(auditDismissControl(b, closeRow, b.listEntities()).some(f => f.startsWith("CLOSE_Z_ORDER")));
  const helpId = b.getId(help);
  const unrelated = () => b.build().ContentProto.Entities.filter(e => e.id !== helpId);
  const before = structuredClone(unrelated());
  patchHelpButton(b, "FacilityManagementUI");
  assert.deepEqual(unrelated(), before);
  assert.equal(b.getId(help), helpId);
  assert.equal(auditDismissControl(b, closeRow, b.listEntities()).some(f => f.startsWith("CLOSE_Z_ORDER")), false);
  const checkGap = neighbor => {
    const h = b.getComponent(help, T), n = b.getComponent(neighbor, T), parent = b.getComponent(w, T);
    const right = n.anchoredPosition.x + (1 - n.Pivot.x) * n.RectSize.x * n.UIScale.x;
    const left = h.anchoredPosition.x - h.Pivot.x * h.RectSize.x * h.UIScale.x;
    assert.ok(Math.abs((left - right) * parent.UIScale.x - 16) < 1e-4);
    assert.ok(effectiveRectSize(b, b.listEntities().find(e => e.id === helpId || e.path.endsWith("/ContextHelpButton")))
      .every(value => Math.abs(value - 88) < 1e-4));
  };
  checkGap(home);
  const once = structuredClone(b.build());
  patchHelpButton(b, "FacilityManagementUI");
  assert.deepEqual(b.build(), once);
  b.patch(home, { enable: true });
  patchHelpButton(b, "FacilityManagementUI");
  checkGap(home);
  b.remove(home);
  patchHelpButton(b, "FacilityManagementUI");
  checkGap(close);
});
