'use strict';
const assert = require('node:assert/strict');
const {UIBuilder} = require('../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {applyObjectiveProgressBar, GAUGE} = require('../../builders/lib/objective_progress_bar.cjs');
const S='MOD.Core.SpriteGUIRendererComponent', U='MOD.Core.UITransformComponent';
const b=UIBuilder.read('ui/QuestAchievementUI.ui');
const originalId=b.getId(GAUGE+'/Fill');
for(const width of [448,540,320]) {
  b.patch(GAUGE,{rect_size:[width,10]});
  applyObjectiveProgressBar(b);
  const count=b.listEntities().length;
  applyObjectiveProgressBar(b);
  assert.equal(b.listEntities().length,count);
  assert.equal(b.getId(GAUGE+'/Fill'),originalId);
  assert(!b.hasComponent(GAUGE,'MOD.Core.MaskComponent'));
  assert.equal(b.getComponent(GAUGE,U).RectSize.y,16);
  const fill=b.getComponent(GAUGE+'/Fill',U);
  assert.deepEqual(fill.RectSize,{x:width-4,y:12});
  assert.deepEqual(fill.Pivot,{x:0,y:0.5});
  assert.equal(fill.anchoredPosition.x,2);
  assert.equal(b.getComponent(GAUGE+'/Fill',S).Type,1);
  for(const p of [GAUGE,GAUGE+'/Fill']) {
    const pixel=b.getComponent(p,'MOD.Core.PixelGUIRendererComponent');
    assert.equal(pixel.Width,1);assert.equal(pixel.Height,1);
    assert.equal(pixel.RaycastTarget,false);assert.equal(b.getComponent(p,S).Enable,false);
  }
  assert.equal(b.getComponent(GAUGE+'/Fill',S).ImageRUID.DataId,'c26a3cc43a2347979a54ad4d35292271');
  assert.equal(b.getComponent(GAUGE,S).Color.a,1);
  assert.equal(b.find(GAUGE+'/Fill').jsonString.enable,false);
  assert.equal(b.getComponent(GAUGE+'/Fill',S).RaycastTarget,false);
  assert(b.getComponent(GAUGE.replace(/Gauge$/,'Progress'),U).anchoredPosition.y-11 > b.getComponent(GAUGE,U).anchoredPosition.y+8);
  assert.equal(b.validate().filter(e=>e.severity==='error').length,0);
}
console.log('PASS plain objective fill, insets, stable UUIDs and idempotent regeneration');
