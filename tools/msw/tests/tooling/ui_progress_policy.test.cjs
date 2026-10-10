'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {UIBuilder} = require('../../builders/lib/project_ui_builder.cjs');
const {applyProgressPolicy,role} = require('../../builders/lib/ui_progress_policy.cjs');
const {SOLID_RUID} = require('../../builders/lib/ui_solid_strip_policy.cjs');
const S='MOD.Core.SpriteGUIRendererComponent', U='MOD.Core.UITransformComponent';
let files=0, checked=0;
for(const file of fs.readdirSync('ui').filter(n=>n.endsWith('.ui'))) {
  const b=UIBuilder.read('ui/'+file); files++;
  const geometry=JSON.stringify(b.listEntities().map(e=>[e.path,b.getId(e.path),b.getComponent(e.path,U)]));
  for(const e of b.listEntities()) if(role(e.path)) {
    checked++;
    // Simulate an older theme generator restoring glossy art before final write.
    b.patchComponent(e.path,S,{ImageRUID:{DataId:'ec95e605d7b24cf18cab62782ca7e5bf'},Type:0});
  }
  applyProgressPolicy(b);
  assert.equal(JSON.stringify(b.listEntities().map(e=>[e.path,b.getId(e.path),b.getComponent(e.path,U)])),geometry);
  const before=JSON.stringify(b.build());
  assert.equal(applyProgressPolicy(b).length,0);
  assert.equal(JSON.stringify(b.build()),before);
  for(const e of b.listEntities()) if(role(e.path)) {
    const s=b.getComponent(e.path,S);
    assert.equal(s.ImageRUID.DataId,SOLID_RUID);assert.equal(s.Type,1);
    if(role(e.path)==='slider') assert.equal(b.getComponent(e.path,'MOD.Core.SliderComponent').FillRectImageRUID.DataId,SOLID_RUID);
  }
}
// 28 earlier surfaces + skill mastery exp bars (10), achievement summary bar (2), scout rate track (1),
// quest objective pixel gauge track/fill template (2, ui_progress_policy role "ObjectiveList/ItemTemplate/Gauge").
assert(files>=41);assert.equal(checked,43);
console.log(`PASS ${files} UI files, ${checked} progress surfaces, geometry preserved, theme repair idempotent`);
