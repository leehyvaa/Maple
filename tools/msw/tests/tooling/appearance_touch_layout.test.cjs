"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyAppearanceTouchLayout, A, CONTROLS } = require("../../builders/patch_appearance_touch_layout.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
const T = "MOD.Core.UITransformComponent";
const X = "MOD.Core.TextGUIRendererComponent";
test("appearance controls fit without overlap and preserve option cards avatars and bindings", () => {
  const b = UIBuilder.read("ui/CharacterDetailUI.ui");
  for (let i = 0; i < 10; i++) {
    b.patch(`${A}/Part${i}`, { pos: [-735, 314 - i * 70], rect_size: [240, 60] });
    b.patchComponent(`${A}/Part${i}`, X, { BestFit: false });
  }
  const before = structuredClone(b.build());
  applyAppearanceTouchLayout(b);
  const after = structuredClone(b.build());
  const allowed = new Set([...CONTROLS, "PageLabel", "Help", ...Array.from({ length: 10 }, (_, i) => `Part${i}/ThemeIcon`)]
    .map(n => `/ui/CharacterDetailUI/${A}/${n}`));
  function omitLayout(value) {
    const copy = structuredClone(value);
    for (const e of copy.ContentProto.Entities) {
      if (!allowed.has(e.path)) continue;
      for (const c of e.jsonString["@components"]) {
        const fields = c["@type"] === T ? ["RectSize", "anchoredPosition", "OffsetMin", "OffsetMax"]
          : c["@type"] === X && /\/(Part\d|RemoveLongcoat|Reset)$/.test(e.path)
            ? ["BestFit", "MinSize", "MaxSize", "FontSize", "Padding", "Overflow", "SizeFit"] : [];
        for (const f of fields) delete c[f];
      }
    }
    return copy;
  }
  assert.deepEqual(omitLayout(after), omitLayout(before));
  const rows = b.listEntities();
  const row = n => rows.find(e => e.path === `/ui/CharacterDetailUI/${A}/${n}`);
  const rect = n => siblingRect(b, row(n));
  for (const n of CONTROLS) {
    assert.ok(effectiveRectSize(b, row(n)).every(x => x >= 88), n);
    const r = rect(n);
    assert.ok(r.x[0] >= -960 && r.x[1] <= 960 && r.y[0] >= -540 && r.y[1] <= 540, n);
  }
  for (let i = 0; i < CONTROLS.length; i++) for (let j = i + 1; j < CONTROLS.length; j++) {
    const a = rect(CONTROLS[i]), z = rect(CONTROLS[j]);
    assert.ok(a.x[1] + 16 <= z.x[0] || z.x[1] + 16 <= a.x[0]
      || a.y[1] + 16 <= z.y[0] || z.y[1] + 16 <= a.y[0], `${CONTROLS[i]} / ${CONTROLS[j]}`);
  }
  assert.equal(rect("AvatarPreview").y[0] - rect("RemoveLongcoat").y[1], 16);
  assert.equal(rect("Cards").y[0] - rect("NextPage").y[1], 16);
  assert.equal(rect("NextPage").y[0] - rect("Help").y[1], 16);
  assert.ok(rect("Help").y[0] - rect("Save").y[1] >= 16);
  assert.ok(rect("PageLabel").x[0] - rect("PreviousPage").x[1] >= 16);
  assert.ok(rect("NextPage").x[0] - rect("PageLabel").x[1] >= 16);
  applyAppearanceTouchLayout(b);
  assert.deepEqual(b.build(), after);
});
