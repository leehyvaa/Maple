"use strict";
// Node loot (2026-10-22) in ManualExplorationUI. Re-running is idempotent and preserves existing UUIDs.
//   NodePrefab/LootMark   pouch on the node's right edge while items lie on the node; tapping it opens the panel.
//   Window/NodeLootPanel  loot grid over the right side of the map, next to the bag. Cells are clones of the bag's
//                         ItemTemplate made by NodeLootUILogic, so a loot cell looks and drags like a bag cell.
// Usage: node tools/msw/builders/patch_node_loot_ui.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ManualExplorationUI" + String.fromCharCode(46) + "ui");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const WINDOW = "ScreenRoot/Window";
const NODE = `${WINDOW}/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab`;
const BAG = `${WINDOW}/InventoryRoot`;
const PANEL = `${WINDOW}/NodeLootPanel`;
// Resource search "주머니" (maplestory_world sprite, 64x60 leaf pouch).
const POUCH = "288ed505d45844c3b717ec9072738b64";
// The map frame spans x -936..480 and y -260..516; the panel sits inside its right edge.
const SIZE = [420, 640], POS = [258, 128];

const b = UIBuilder.read(FILE);
const copy = (from, to, type) => b.upsertComponent(to, type, structuredClone(b.getComponent(from, type)));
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

// Pouch mark: right edge of the node, between the oasis palm (top-right) and the type badge.
const mark = `${NODE}/LootMark`;
b.button(mark, "", { pos: [50, -12], rect_size: [44, 42], image_ruid: POUCH, bg_color: "#FFFFFF", enable: false });
b.patchComponent(mark, S, { PreserveSprite: 0, Type: 0 });
b.patchComponent(mark, T, { Text: "" });
placeChild(NODE, "LootMark", "TypeBadge");

// Panel frame and title share the bag's look.
b.sprite(PANEL, { pos: POS, rect_size: SIZE, enable: false, raycast: true });
copy(BAG, PANEL, S);
b.text(`${PANEL}/Title`, "ui.manual.loot.title", { pos: [0, 280], rect_size: [320, 44] });
copy(`${BAG}/Title`, `${PANEL}/Title`, T);
b.patchComponent(`${PANEL}/Title`, T, { Text: "ui.manual.loot.title", IsLocalizationKey: true });
b.button(`${PANEL}/CloseButton`, "", { pos: [170, 280], rect_size: [72, 72] });
for (const type of [S, B, T]) copy(`${BAG}/CloseButton`, `${PANEL}/CloseButton`, type);
b.sprite(`${PANEL}/CloseButton/Icon`, { pos: [0, 0], rect_size: [44, 44], raycast: false });
copy(`${BAG}/CloseButton/Icon`, `${PANEL}/CloseButton/Icon`, S);
// 3 x 4 cells of 112 (the bag's grid); NodeLootUILogic lays the clones out inside this host.
b.empty(`${PANEL}/Cells`, { pos: [0, 40], rect_size: [390, 490] });
b.text(`${PANEL}/Hint`, "", { pos: [0, -232], rect_size: [390, 52] });
copy(`${BAG}/DetailText`, `${PANEL}/Hint`, T);
b.patchComponent(`${PANEL}/Hint`, T, { Text: "" });
// Bottom row: page arrows and count on the left, take button on the right.
for (const [name, x, label] of [["PrevButton", -168, "<"], ["NextButton", -60, ">"]]) {
  b.button(`${PANEL}/${name}`, label, { pos: [x, -286], rect_size: [56, 56] });
  for (const type of [S, B]) copy(`${WINDOW}/AbandonButton`, `${PANEL}/${name}`, type);
  b.patchComponent(`${PANEL}/${name}`, T, { Text: label, FontSize: 30, Bold: true });
}
b.text(`${PANEL}/PageText`, "", { pos: [-114, -286], rect_size: [52, 40] });
copy(`${BAG}/DetailText`, `${PANEL}/PageText`, T);
b.patchComponent(`${PANEL}/PageText`, T, { Text: "", Alignment: 4 });
b.button(`${PANEL}/TakeButton`, "ui.manual.loot.take", { pos: [104, -286], rect_size: [176, 60] });
for (const type of [S, B, T]) copy(`${WINDOW}/AbandonButton`, `${PANEL}/TakeButton`, type);
b.patchComponent(`${PANEL}/TakeButton`, T, { Text: "ui.manual.loot.take", IsLocalizationKey: true });
placeChild(WINDOW, "NodeLootPanel", "InventoryRoot");

b.write(FILE, { lint: true, strict: false });
console.log(JSON.stringify({ lootMark: b.getId(mark), panel: b.getId(PANEL) }));
