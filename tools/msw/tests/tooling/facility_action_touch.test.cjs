"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyFacilityActionTouch, S, D } = require("../../builders/patch_facility_action_touch.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
const TRANSFORM = "MOD.Core.UITransformComponent";
const TEXT = "MOD.Core.TextGUIRendererComponent";
test("facility actions keep touch size gaps containment identities and virtual roster", () => {
  const b = UIBuilder.read("ui/FacilityManagementUI.ui");
  const touch = [`${S}/Preference`, `${S}/Upgrade`, `${D}/Close`, `${D}/Cancel`, `${D}/Confirm`];
  for (let i = 1; i <= 3; i++) {
    for (const name of ["ActionButton", "InstantButton"]) touch.push(`${S}/Slot${i}/${name}`);
  }
  // Restore undersized controls in memory so subsequent runs still exercise repair.
  for (const p of touch) b.patch(p, { rect_size: [b.getComponent(p, TRANSFORM).RectSize.x, 60] });
  for (const p of touch.filter(p => /\/Slot\d\//.test(p))) b.patchComponent(p, TEXT, { BestFit: false });
  const before = structuredClone(b.build());
  applyFacilityActionTouch(b);
  const after = structuredClone(b.build());
  const allowed = new Set([...touch, S + "/MessageText", D, D + "/Title", D + "/Summary"]
    .map(p => "/ui/FacilityManagementUI/" + p));
  function withoutAllowedFields(value) {
    const copy = structuredClone(value);
    for (const e of copy.ContentProto.Entities) {
      if (!allowed.has(e.path)) continue;
      for (const c of e.jsonString["@components"]) {
        const fields = c["@type"] === TRANSFORM
          ? ["RectSize", "anchoredPosition", "OffsetMin", "OffsetMax"]
          : c["@type"] === TEXT && (/\/Slot\d\/(ActionButton|InstantButton)$/.test(e.path) || e.path.endsWith("/MessageText"))
            ? ["BestFit", "MinSize", "MaxSize", "Overflow", "SizeFit"] : [];
        for (const field of fields) delete c[field];
      }
    }
    return copy;
  }
  assert.deepEqual(withoutAllowedFields(after), withoutAllowedFields(before));
  const rows = b.listEntities();
  const row = p => rows.find(e => e.path === "/ui/FacilityManagementUI/" + p);
  const rect = p => siblingRect(b, row(p));
  for (const p of touch) assert.ok(effectiveRectSize(b, row(p)).every(n => n >= 88), p);
  for (let i = 1; i <= 3; i++) {
    const slot = `${S}/Slot${i}`;
    const a = rect(slot + "/ActionButton"), z = rect(slot + "/InstantButton");
    assert.deepEqual(z.x, a.x);
    assert.deepEqual(a.x, [-150,150]);
    assert.equal(rect(slot + "/StatusText").y[0] - a.y[1], 5);
    for (const name of ["ActionButton", "InstantButton"]) {
      const child = rect(slot + "/" + name);
      assert.ok(child.x[0] >= -193 + 16 && child.x[1] <= 193 - 16);
      assert.ok(child.y[0] >= -177 + 16);
      assert.equal(b.getComponent(slot + "/" + name, TEXT).BestFit, true);
    }
  }
  assert.ok(rect(S + "/MessageText").x[0] - rect(S + "/Preference").x[1] >= 16);
  assert.ok(rect(S + "/Upgrade").x[0] - rect(S + "/MessageText").x[1] >= 16);
  assert.ok(rect(D + "/Close").x[0] - rect(D + "/Title").x[1] >= 16);
  assert.ok(rect(D + "/RosterGrid").y[0] - rect(D + "/Summary").y[1] >= 16);
  assert.ok(rect(D + "/Summary").y[0] - rect(D + "/Confirm").y[1] >= 16);
  assert.ok(rect(D + "/Confirm").y[0] >= -410 + 16);
  applyFacilityActionTouch(b);
  assert.deepEqual(b.build(), after);
});
