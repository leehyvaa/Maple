"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyLabeledActions } = require("../../builders/patch_labeled_action_buttons.cjs");
const { effectiveRectSize, auditDismissControl } = require("../../audit_ui_qa.cjs");
test("labeled actions preserve bindings and layout while repairing tint and touch height", () => {
  for (const name of ["ExpeditionMaintenanceUI", "OperationsAdminUI"]) {
    const b = UIBuilder.read(`ui/${name}.ui`);
    if (name === "OperationsAdminUI") b.patch("ScreenRoot/SafeArea/Window/CloseButton", { rect_size: [140, 62] });
    else for (const key of ["CloseButton", "RetryButton"]) {
      b.patchComponent("ScreenRoot/PromotionPersonalityPopup/Window/" + key,
        "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 26 / 255, g: 26 / 255, b: 26 / 255, a: 60 / 255 } });
    }
    const before = structuredClone(b.build());
    applyLabeledActions(b, name);
    const after = structuredClone(b.build());
    for (let i = 0; i < before.ContentProto.Entities.length; i++) {
      const old = before.ContentProto.Entities[i];
      const next = after.ContentProto.Entities[i];
      assert.equal(old.id, next.id);
      const relevant = name === "OperationsAdminUI"
        ? old.path.endsWith("/Window/CloseButton")
        : /\/PromotionPersonalityPopup\/Window\/(CloseButton|RetryButton)$/.test(old.path);
      if (!relevant) { assert.deepEqual(old, next); continue; }
      const component = name === "OperationsAdminUI" ? "MOD.Core.UITransformComponent" : "MOD.Core.SpriteGUIRendererComponent";
      for (const c of old.jsonString["@components"]) {
        if (c["@type"] !== component) continue;
        if (name === "OperationsAdminUI") {
          const difference = 88 - c.RectSize.y;
          c.RectSize.y = 88;
          c.OffsetMin.y -= c.Pivot.y * difference;
          c.OffsetMax.y += (1 - c.Pivot.y) * difference;
        } else c.Color = { r: 1, g: 1, b: 1, a: 1 };
      }
      assert.deepEqual(old, next);
      const row = b.listEntities().find(e => e.path === old.path);
      assert.ok(effectiveRectSize(b, row).every(value => value >= 88));
      assert.equal(b.getComponent(old.path, "MOD.Core.SpriteGUIRendererComponent").Color.a, 1);
      if (row.name === "CloseButton") assert.deepEqual(auditDismissControl(b, row), []);
    }
    applyLabeledActions(b, name);
    assert.deepEqual(b.build(), after);
  }
});
