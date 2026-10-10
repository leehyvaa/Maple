"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyDispatchChoiceTouch, D, M, GRADES, TOOLS } = require("../../builders/patch_dispatch_choice_touch.cjs");
const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
test("dispatch choice targets preserve scaled skins and recycled lists with sixteen-unit gaps", () => {
  const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  const original = structuredClone(b.build());
  const dungeonRows = Array.from({ length: 5 }, (_, i) => `${D}/Dungeon${i + 1}Button`);
  const gradeRows = GRADES.map(x => `${D}/${x}`), toolbar = TOOLS.map(x => `${M}/Toolbar/${x}`);
  const targets = [...dungeonRows, ...gradeRows, ...toolbar, `${D}/DropPopup/Close`];
  const changed = new Set([...targets, `${D}/DropPopup/Title`, `${D}/DropPopup/List`].map(x => `/ui/ExpeditionDispatchUI/${x}`));
  applyDispatchChoiceTouch(b);
  const result = structuredClone(b.build());
  assert.equal(original.ContentProto.Entities.length, result.ContentProto.Entities.length);
  for (const e of original.ContentProto.Entities) {
    const actual = result.ContentProto.Entities.find(x => x.id === e.id);
    const normalize = entity => {
      const n = structuredClone(entity);
      if (changed.has(n.path)) n.jsonString['@components'] = n.jsonString['@components'].map(c => {
        if (c['@type'] === 'MOD.Core.UITransformComponent') {
          for (const key of ['RectSize', 'anchoredPosition', 'OffsetMin', 'OffsetMax']) delete c[key];
        }
        if (n.path.endsWith('/DropPopup/Title') && c['@type'] === 'MOD.Core.TextGUIRendererComponent') {
          for (const key of ['BestFit', 'MinSize', 'MaxSize', 'Overflow', 'SizeFit']) delete c[key];
        }
        return c;
      });
      return n;
    };
    assert.deepEqual(normalize(actual), normalize(e), e.path);
  }
  const rows = b.listEntities(), row = p => rows.find(e => e.path === `/ui/ExpeditionDispatchUI/${p}`);
  const rect = p => siblingRect(b, row(p));
  for (const p of targets) assert.ok(effectiveRectSize(b, row(p)).every(n => n >= 88 - 1e-7), p);
  for (const group of [dungeonRows, gradeRows]) {
    for (let i = 1; i < group.length; i++) assert.ok(rect(group[i - 1]).y[0] - rect(group[i]).y[1] >= 16 - 1e-7);
    assert.ok(rect(group[0]).y[1] <= 304 && rect(group[4]).y[0] >= -304);
  }
  for (let i = 1; i < toolbar.length; i++) assert.ok(rect(toolbar[i]).x[0] - rect(toolbar[i - 1]).x[1] >= 16);
  for (let i = 0; i < 5; i++) assert.equal(rect(dungeonRows[i]).y[0], rect(gradeRows[i]).y[0]);
  const close = rect(`${D}/DropPopup/Close`), title = rect(`${D}/DropPopup/Title`), list = rect(`${D}/DropPopup/List`);
  const popupSize=b.getComponent(`${D}/DropPopup`,'MOD.Core.UITransformComponent').RectSize;
  assert.ok(close.x[1] <= popupSize.x/2 && close.y[1] <= popupSize.y/2);
  assert.ok(close.x[0] - title.x[1] >= 16 && close.y[0] - list.y[1] >= 16);
  assert.ok(title.y[0] - list.y[1] >= 16 && list.y[0] >= -289);
  applyDispatchChoiceTouch(b); assert.deepEqual(b.build(), result);
});
