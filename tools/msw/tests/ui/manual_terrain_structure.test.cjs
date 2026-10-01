"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const root = path.resolve(__dirname, "../../../..");
const { UIBuilder } = require(path.join(root, ".agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs"));
const b = UIBuilder.read(path.join(root, "ui/ManualExplorationUI.ui"));
const clip = "ScreenRoot/Window/MapPanel/GraphClip";
const terrain = `${clip}/TerrainLayer`;
assert(b.hasComponent(clip, "MOD.Core.MaskComponent"));
assert(b.find(terrain).jsonString.displayOrder < b.find(`${clip}/GraphHost`).jsonString.displayOrder,
  "Terrain must be beneath the interactive node graph");
assert.equal(b.find(terrain).jsonString.enable, false);
const children = b.listEntities().filter(e => e.path.startsWith(`/ui/ManualExplorationUI/${terrain}/`));
assert.equal(children.length, 9);
for (let i = 1; i <= 9; i++) {
  const tile = `${terrain}/Tile${i}`;
  const sprite = b.getComponent(tile, "MOD.Core.SpriteGUIRendererComponent");
  const tr = b.getComponent(tile, "MOD.Core.UITransformComponent");
  assert.equal(sprite.RaycastTarget, false);
  assert.equal(sprite.Type, 0);
  assert.equal(tr.ActivePlatform, 255);
  assert.equal(tr.RectSize.x, tr.RectSize.y);
  assert.equal(tr.Pivot.x, 0.5);
  assert.equal(tr.Pivot.y, 0.5);
}
console.log("PASS: authored terrain clipping, graph order, nine square tiles and input/platform settings");
