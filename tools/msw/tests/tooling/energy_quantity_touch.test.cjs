"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyEnergyQuantityTouch, P } = require("../../builders/patch_energy_quantity_touch.cjs");
const { siblingRect, effectiveRectSize } = require("../../audit_ui_qa.cjs");
test("energy quantity touch buttons preserve purchase controls and count gaps", () => {
  const b = UIBuilder.read("ui/HeadquartersUI.ui");
  const before = structuredClone(b.build());
  const expected = structuredClone(before);
  for (const name of ['Minus', 'Plus', 'Count']) {
    const e = expected.ContentProto.Entities.find(e => e.path === `/ui/HeadquartersUI/${P}/QuantityRow/${name}`);
    const t = e.jsonString['@components'].find(c => c['@type'] === 'MOD.Core.UITransformComponent');
    const [width, height] = name === 'Count' ? [152, 72] : [88, 88];
    const dx = width - t.RectSize.x, dy = height - t.RectSize.y;
    t.RectSize = {x:width,y:height};
    t.OffsetMin.x -= t.Pivot.x*dx; t.OffsetMax.x += (1-t.Pivot.x)*dx;
    t.OffsetMin.y -= t.Pivot.y*dy; t.OffsetMax.y += (1-t.Pivot.y)*dy;
  }
  applyEnergyQuantityTouch(b); assert.deepEqual(b.build(),expected);
  const rows = b.listEntities(), row = p => rows.find(e=>e.path===`/ui/HeadquartersUI/${P}/${p}`);
  const rect = p=>siblingRect(b,row(p));
  for(const name of ['Minus','Plus']) assert.deepEqual(effectiveRectSize(b,row('QuantityRow/'+name)),[88,88]);
  assert.ok(rect('QuantityRow/Count').x[0]-rect('QuantityRow/Minus').x[1]>=16);
  assert.ok(rect('QuantityRow/Plus').x[0]-rect('QuantityRow/Count').x[1]>=16);
  assert.ok(rect('Desc').y[0]-rect('QuantityRow').y[1]>=16);
  assert.ok(rect('QuantityRow').y[0]-rect('Summary').y[1]>=16);
  applyEnergyQuantityTouch(b); assert.deepEqual(b.build(),expected);
});
