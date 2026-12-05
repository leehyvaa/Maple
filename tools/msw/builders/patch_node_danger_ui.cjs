"use strict";
// Danger skulls (2026-10-24) in ManualExplorationUI. Re-running is idempotent and preserves existing UUIDs.
//   NodePrefab/DangerMark          dark plate under a node linked to the squad's node; hidden at zero skulls.
//   NodePrefab/DangerMark/Skull1~3 skull slots; ManualExplorationMapPresenterLogic.ApplyDangerMark lights and
//                                  centres the first N and sets their opacity from the read's accuracy tier.
// Usage: node tools/msw/builders/patch_node_danger_ui.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ManualExplorationUI" + String.fromCharCode(46) + "ui");
const S = "MOD.Core.SpriteGUIRendererComponent";
const NODE = "ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab";
// MSW public purple skull (frame 3 of skill animationclip 3c279d785875440a99e57cdfd5732882), already used by
// UI.EVENT_FEEDBACK.SKULL; about 250x270, so slots keep that aspect.
const SKULL = "b2b2128f78f74a839ba688a3592acd03";
// Below the node (92x88) and its type badge (y -34..-6); the "!" and boss marker sit above it.
const PLATE_POS = [0, -54], PLATE_SIZE = [78, 30], SKULL_SIZE = [22, 24], SPACING = 22;

const b = UIBuilder.read(FILE);
const ui = "/ui/ManualExplorationUI/";
function placeChild(parent, name, after) {
  // Siblings sorted by displayOrder; `name` moves to sit right after `after`.
  const names = b.entities.map((e) => b._entityJson(e))
    .filter((j) => j.path.slice(0, j.path.lastIndexOf("/")) === ui + parent && j.name !== name)
    .sort((x, y) => x.displayOrder - y.displayOrder).map((j) => j.name);
  const at = names.indexOf(after) + 1;
  if (at === 0) throw new Error(`${parent}/${after} missing`);
  names.splice(at, 0, name);
  names.forEach((child, index) => b.patch(`${parent}/${child}`, { display_order: index }));
}

const mark = `${NODE}/DangerMark`;
b.sprite(mark, { pos: PLATE_POS, rect_size: PLATE_SIZE, color: { r: 0.05, g: 0.03, b: 0.08, a: 0.72 },
  raycast: false, enable: false });
for (let index = 1; index <= 3; index += 1) {
  const slot = `${mark}/Skull${index}`;
  b.sprite(slot, { pos: [(index - 2) * SPACING, 0], rect_size: SKULL_SIZE, image_ruid: SKULL, color: "#FFFFFF",
    sprite_type: 0, raycast: false });
  b.patchComponent(slot, S, { PreserveSprite: 0 });
}
placeChild(NODE, "DangerMark", "LootMark");

b.write(FILE, { lint: true, strict: false });
console.log(JSON.stringify({ dangerMark: b.getId(mark) }));
