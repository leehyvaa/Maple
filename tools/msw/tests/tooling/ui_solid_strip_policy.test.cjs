'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {UIBuilder} = require('../../builders/lib/project_ui_builder.cjs');
const {SOLID_RUID, stripRole, applySolidStripPolicy} = require('../../builders/lib/ui_solid_strip_policy.cjs');
const S = 'MOD.Core.SpriteGUIRendererComponent', U = 'MOD.Core.UITransformComponent';
let files = 0, surfaces = 0, zeroWidth = 0, nativeFilled = 0;
for (const file of fs.readdirSync('ui').filter(n => n.endsWith('.ui'))) {
  const b = UIBuilder.read('ui/' + file); files++;
  const paths = b.listEntities().map(e => e.path);
  const originals = new Map(paths.map(p => [p, structuredClone(b.getComponent(p, S))]));
  const geometry = JSON.stringify(paths.map(p => [p, b.getId(p), b.getComponent(p, U)]));
  const targets = paths.filter(p => stripRole(b, p));
  applySolidStripPolicy(b);
  assert.equal(JSON.stringify(paths.map(p => [p, b.getId(p), b.getComponent(p, U)])), geometry);
  for (const p of paths) {
    const s = b.getComponent(p, S), old = originals.get(p);
    if (!targets.includes(p)) { assert.deepEqual(s, old); continue; }
    surfaces++;
    if (b.getComponent(p, U).RectSize.x <= 1) zeroWidth++;
    if (s.Type === 3) nativeFilled++;
    assert.equal(s.ImageRUID.DataId, SOLID_RUID);
    for (const k of ['Type', 'FillAmount', 'FillMethod', 'FillOrigin', 'RaycastTarget', 'Enable']) assert.deepEqual(s[k], old[k]);
    if (![ 'be1c64218e8549498fd2bb5fd44a37e4', '4c276fb0f112432cb5a42f36f1be2d17', '07a2c0f92d3041a5be77eeec75975bdb',
      '6a379e281f664c8992b6cac142b2e798'].includes(old.ImageRUID.DataId)) assert.deepEqual(s.Color, old.Color);
  }
  const first = JSON.stringify(b.build());
  assert.equal(applySolidStripPolicy(b).length, 0);
  assert.equal(JSON.stringify(b.build()), first);
}
// A regenerated faded divider must repair once, without multiplying its tint again.
const demo = new UIBuilder('StripPolicyTest');
demo.sprite('Divider', {rect_size: [200, 3], image_ruid: 'be1c64218e8549498fd2bb5fd44a37e4', color: '#FFFFFF'});
applySolidStripPolicy(demo);
assert.equal(demo.getComponent('Divider', S).Color.r, 178/255);
assert.equal(applySolidStripPolicy(demo).length, 0);
// The tapered blue divider flattens only on tab/selection indicators; tooltip dividers keep the art.
const TAPERED = '6a379e281f664c8992b6cac142b2e798';
const tabs = new UIBuilder('TaperedIndicatorTest');
tabs.empty('Tab', {rect_size: [200, 60]});
tabs.sprite('Tab/Selected', {rect_size: [180, 8], image_ruid: TAPERED, color: '#FFFFFF', sprite_type: 0});
tabs.sprite('Divider', {rect_size: [300, 3], image_ruid: TAPERED, color: '#FFFFFF', sprite_type: 0});
tabs.sprite('Accent', {rect_size: [276, 6], image_ruid: TAPERED, color: '#FFFFFF', sprite_type: 0});
assert.deepEqual(applySolidStripPolicy(tabs), ['/ui/TaperedIndicatorTest/Tab/Selected']);
assert.equal(tabs.getComponent('Tab/Selected', S).Color.b, 225/255);
assert.equal(tabs.getComponent('Divider', S).ImageRUID.DataId, TAPERED);
assert.equal(tabs.getComponent('Accent', S).ImageRUID.DataId, TAPERED);
assert.equal(applySolidStripPolicy(tabs).length, 0);
assert(files >= 41); assert(surfaces >= 100); assert(zeroWidth >= 4); assert(nativeFilled >= 6);
console.log(`PASS ${files} UI files / ${surfaces} solid strips; ${zeroWidth} empty fills, ${nativeFilled} native Filled bars; geometry, inputs and fill values preserved`);
