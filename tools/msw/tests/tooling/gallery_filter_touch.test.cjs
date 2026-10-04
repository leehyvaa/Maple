"use strict";
const test = require('node:test');
const assert = require('node:assert/strict');
const { UIBuilder } = require('../../builders/lib/project_ui_builder.cjs');
const { applyGalleryFilterTouch, G } = require('../../builders/patch_gallery_filter_touch.cjs');
const { siblingRect, effectiveRectSize } = require('../../audit_ui_qa.cjs');
test('gallery filters and sort choices preserve scaled skins and virtual roster with safe gaps', () => {
  const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');
  const before=structuredClone(b.build());
  const targets=[G,`${G}/Instructors`].flatMap(group=>['Filter0','Filter1','Filter2','Sort'].map(n=>`${group}/${n}`));
  targets.push(...[0,1].map(i=>`${G}/SortMenu/Option${i}`),`${G}/Empty/Reset`);
  const allowed=new Set([...targets,`${G}/SortMenu`].map(p=>`/ui/ExpeditionMaintenanceUI/${p}`));
  applyGalleryFilterTouch(b);
  const after=structuredClone(b.build());
  function comparable(e) {
    const copy=structuredClone(e);
    if(allowed.has(copy.path)) for(const c of copy.jsonString['@components']) if(c['@type']==='MOD.Core.UITransformComponent') {
      for(const k of ['RectSize','anchoredPosition','OffsetMin','OffsetMax']) delete c[k];
    }
    return copy;
  }
  assert.equal(before.ContentProto.Entities.length,after.ContentProto.Entities.length);
  for(const e of before.ContentProto.Entities) assert.deepEqual(comparable(after.ContentProto.Entities.find(x=>x.id===e.id)),comparable(e));
  const rows=b.listEntities(), row=p=>rows.find(e=>e.path===`/ui/ExpeditionMaintenanceUI/${p}`), rect=p=>siblingRect(b,row(p));
  for(const p of targets) assert.ok(effectiveRectSize(b,row(p)).every(n=>n>=88-1e-7),p);
  for(const group of [G,`${G}/Instructors`]) {
    for(let i=1;i<3;i++) assert.ok(rect(`${group}/Filter${i}`).x[0]-rect(`${group}/Filter${i-1}`).x[1]>=16-1e-7);
    assert.ok(rect(`${group}/Filter0`).y[0]-rect(`${group}/RosterGrid`).y[1]>=16-1e-7);
  }
  assert.ok(rect(`${G}/SortMenu/Option0`).y[0]-rect(`${G}/SortMenu/Option1`).y[1]>=16);
  // Name and promotion sorting were removed; only level and loyalty remain.
  assert.ok(!row(`${G}/SortMenu/Option2`)&&!row(`${G}/SortMenu/Option3`));
  assert.equal(b.getComponent(`${G}/SortMenu/Option1`,'MOD.Core.TextGUIRendererComponent').Text,'ui.maintenance.detail.sort_loyalty');
  assert.ok(rect(`${G}/Sort`).y[0]-rect(`${G}/SortMenu`).y[1]>=16);
  assert.ok(rect(`${G}/Empty/Message`).y[0]-rect(`${G}/Empty/Reset`).y[1]>=16);
  applyGalleryFilterTouch(b); assert.deepEqual(b.build(),after);
});
