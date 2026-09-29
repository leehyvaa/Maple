"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("../../builders/lib/patch_authored_layout.cjs");
test("authored layout patches preserve scale rotation and platform fields independently of snapshots", () => {
  const b = new UIBuilder('Fixture');
  b.button('Control', 'name', { rect_size: [220, 160] });
  const type = 'MOD.Core.UITransformComponent';
  b.patchComponent('Control', type, { UIScale: {x:0.4,y:0.4,z:1}, Scale:{x:0.4,y:0.4,z:1},
    Rotation:{x:0,y:0,z:15}, ZRotation:15, ActivePlatform:1, Enable:false });
  const before = structuredClone(b.build());
  patchAuthoredLayout(b,'Control',{pos:[30,-20],rect_size:[220,220]});
  const after = structuredClone(b.build());
  const t = b.getComponent('Control',type);
  assert.deepEqual(t.UIScale,{x:0.4,y:0.4,z:1});
  assert.equal(t.ActivePlatform,1); assert.equal(t.Enable,false); assert.equal(t.ZRotation,15);
  assert.equal(t.RectSize.y*t.UIScale.y,88);
  assert.notDeepEqual(after,before);
  patchAuthoredLayout(b,'Control',{pos:[30,-20],rect_size:[220,220]});
  assert.deepEqual(b.build(),after);
  b.patchComponent('Control',type,{ActivePlatform:255});
  assert.notDeepEqual(b.build(),after); // Comparison is not a reference to the mutable builder.
});
