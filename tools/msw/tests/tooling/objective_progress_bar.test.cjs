'use strict';
const assert = require('node:assert/strict');
const {UIBuilder} = require('../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {applyObjectiveProgressBar, GAUGE, ART} = require('../../builders/lib/objective_progress_bar.cjs');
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
  assert(b.hasComponent(GAUGE,'MOD.Core.MaskComponent'));
  assert.equal(b.getComponent(GAUGE,U).RectSize.y,16);
  const track=b.getComponent(GAUGE+'/Track',U),fill=b.getComponent(GAUGE+'/Fill',U);
  assert.deepEqual(fill.RectSize,track.RectSize);
  assert(Math.abs(track.RectSize.x-width*ART.width/ART.w)<0.0001);
  assert.equal(b.getComponent(GAUGE+'/Fill',S).Type,3);
  assert.equal(b.getComponent(GAUGE+'/Track',S).ImageRUID.DataId,'9c90236aa2d2448e9ebb0836e75025ed');
  assert.equal(b.getComponent(GAUGE,S).Color.a,0);
  assert.equal(b.find(GAUGE+'/Fill').jsonString.enable,false);
  assert.equal(b.getComponent(GAUGE+'/Fill',S).RaycastTarget,false);
  assert(b.getComponent(GAUGE.replace(/Gauge$/,'Progress'),U).anchoredPosition.y-11 > b.getComponent(GAUGE,U).anchoredPosition.y+8);
  assert.equal(b.validate().filter(e=>e.severity==='error').length,0);
}
console.log('PASS loading-strip gauge geometry, clipping, stable UUIDs and idempotent regeneration');
