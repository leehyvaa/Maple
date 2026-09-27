"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { compensateCloseScale, MODALS, WINDOW } = require("../../builders/patch_modal_close_scale.cjs");
const { effectiveRectSize, auditDismissControl } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";

test("modal close compensation preserves chrome and enforces 88 through ancestor scales", () => {
  for (const name of MODALS) {
    const b = UIBuilder.read(`ui/${name}.ui`);
    const button = `${WINDOW}/CloseButton`;
    b.patchComponent(button, T, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
    const row = b.listEntities().find(e => e.path === `/ui/${name}/${button}`);
    assert.ok(auditDismissControl(b, row, b.listEntities()).includes("CLOSE_HIT_TARGET"));
    const original = structuredClone(b.build());
    compensateCloseScale(b);
    const expected = structuredClone(original);
    const oldTransform = expected.ContentProto.Entities.find(e => e.path === row.path)
      .jsonString["@components"].find(c => c["@type"] === T);
    oldTransform.UIScale = structuredClone(b.getComponent(button, T).UIScale);
    oldTransform.Scale = structuredClone(oldTransform.UIScale);
    assert.deepEqual(b.build(), expected);
    assert.ok(effectiveRectSize(b, row).every(value => Math.abs(value - 88) < 1e-5));
    assert.deepEqual(auditDismissControl(b, row, b.listEntities()), []);
    compensateCloseScale(b);
    assert.deepEqual(b.build(), expected);
    b.patchComponent("ScreenRoot/SafeArea", T, { UIScale: { x: 0.75, y: 1.4, z: 1 } });
    compensateCloseScale(b);
    assert.ok(effectiveRectSize(b, row).every(value => Math.abs(value - 88) < 1e-5));
    b.patchComponent(WINDOW, T, { UIScale: { x: 0, y: 1, z: 1 } });
    assert.throws(() => compensateCloseScale(b), /Invalid modal ancestor scale/);
  }
});
