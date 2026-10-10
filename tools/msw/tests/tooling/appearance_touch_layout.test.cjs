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
  const rect = n => {
    const r = siblingRect(b, row(n));
    if (n.startsWith("CategoryGroups/")) {
      const p = b.getComponent(`${A}/CategoryGroups`, T).anchoredPosition;
      r.x = r.x.map(x => x + p.x); r.y = r.y.map(y => y + p.y);
    }
    return r;
  };
  for (const n of CONTROLS) {
    assert.ok(effectiveRectSize(b, row(n)).every(x => x >= 88), n);
    const r = rect(n);
    assert.ok(r.x[0] >= -960 && r.x[1] <= 960 && r.y[0] >= -540 && r.y[1] <= 540, n);
  }
  for (let i = 0; i < CONTROLS.length; i++) for (let j = i + 1; j < CONTROLS.length; j++) {
    const a = rect(CONTROLS[i]), z = rect(CONTROLS[j]);
    const gap = CONTROLS[i].startsWith("CategoryGroups/") && CONTROLS[j].startsWith("CategoryGroups/") ? 4 : 16;
    assert.ok(a.x[1] + gap <= z.x[0] || z.x[1] + gap <= a.x[0]
      || a.y[1] + gap <= z.y[0] || z.y[1] + gap <= a.y[0], `${CONTROLS[i]} / ${CONTROLS[j]}`);
  }
  assert.ok(rect("AvatarPreview").y[0] - rect("RemoveLongcoat").y[1] >= 16,'Current preview/preset layout retains the minimum gap');
  assert.equal(rect("Cards").y[0] - rect("NextPage").y[1], 16);
  assert.equal(rect("NextPage").y[0] - rect("Help").y[1], 16);
  assert.ok(rect("Help").y[0] - rect("Save").y[1] >= 16);
  assert.ok(rect("PageLabel").x[0] - rect("PreviousPage").x[1] >= 16);
  assert.ok(rect("NextPage").x[0] - rect("PageLabel").x[1] >= 16);
  applyAppearanceTouchLayout(b);
  assert.deepEqual(b.build(), after);
});

test("three account preset slots fit below preview with independent 88px save/load and confirmation", () => {
  const b=UIBuilder.read("ui/CharacterDetailUI.ui");
  const rows=b.listEntities();
  const row=n=>rows.find(e=>e.path===`/ui/CharacterDetailUI/${A}/${n}`);
  const rect=n=>siblingRect(b,row(n));
  const panel=rect("Presets");
  const controls=["Slot1","Slot2","Slot3","Save","Load"];
  const local=controls.map(n=>siblingRect(b,row(`Presets/${n}`)));
  for(let i=0;i<controls.length;i++) {
    assert.ok(effectiveRectSize(b,row(`Presets/${controls[i]}`)).every(x=>x>=88));
    const r=local[i];
    assert.ok(r.x[0]>=-310 && r.x[1]<=310 && r.y[0]>=-114 && r.y[1]<=114);
    for(let j=i+1;j<controls.length;j++) {
      const z=local[j];
      assert.ok(r.x[1]+14<=z.x[0] || z.x[1]+14<=r.x[0]
        || r.y[1]+10<=z.y[0] || z.y[1]+10<=r.y[0],`${controls[i]} / ${controls[j]}`);
    }
  }
  assert.ok(rect("RemoveLongcoat").y[0]-panel.y[1]>=16);
  assert.ok(panel.y[0]-rect("StatusText").y[1]>=12);
  assert.equal(b.find(`${A}/PresetConfirm`).jsonString.enable,false);
  assert.equal(b.getComponent(`${A}/PresetConfirm/Dimmer`,"MOD.Core.SpriteGUIRendererComponent").RaycastTarget,true);
  for(const n of ["Yes","No"]) assert.ok(effectiveRectSize(b,row(`PresetConfirm/Panel/${n}`)).every(x=>x>=88));
});
