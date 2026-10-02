"use strict";
// Warehouse (ExpeditionMaintenanceUI equipment / growth-item tabs) on one 1480-unit body:
// six equal category tabs span the body, the item panel starts on the first tab's left edge,
// and the equipment detail and the consumable/material/skill-stone detail share one frame
// (same position, size, title band and bottom action row). Action buttons sit inside the
// frame with a 24-unit margin. UISafeContentLayoutLogic widens the body at runtime and
// centres GridView columns so both side gutters stay equal.
// Usage: node tools/msw/builders/patch_warehouse_layout_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
const W = "ScreenRoot/Window";
const T = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);
const U = "MOD.Core.UITransformComponent";
// Compact glossy buttons keep a 0.4 scale (their rect is 2.5x the on-screen size). patch()
// rebuilds the transform, so the scale is restored explicitly or the policy rescales again.
function compact(p, pos, onScreen) {
  b.patch(p, { pos, rect_size: [onScreen[0] * 2.5, onScreen[1] * 2.5] });
  b.patchComponent(p, U, { UIScale: { x: 0.4, y: 0.4, z: 1 }, Scale: { x: 0.4, y: 0.4, z: 1 } });
}
const slate = { r: 0.3, g: 0.4, b: 0.54, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };

const BODY = 1480, GAP = 20, DETAIL_W = 456, PANEL_Y = -75, PANEL_H = 760;
const left = -BODY / 2 + 2, right = BODY / 2 - 2;
const listW = right - left - DETAIL_W - GAP, listX = left + listW / 2;
const detailX = right - DETAIL_W / 2;

// Category tabs: equal widths (scale 0.4 compact art, so rect = 2.5x on-screen size).
const tabs = ["WEAPON", "ARMOR", "ACCESSORY", "CONSUMABLE", "MATERIAL", "SKILL_STONE"];
const tabGap = 12, tabW = (right - left - tabGap * 5) / 6;
tabs.forEach((name, i) => {
  compact(`${W}/WarehouseTabs/${name}`, [left + tabW / 2 + i * (tabW + tabGap), 0], [tabW, 88]);
});
b.patch(`${W}/WarehouseTabs`, { rect_size: [BODY, 72] });

for (const tab of ["EquipmentTab", "GrowthItemsTab"]) b.patch(`${W}/${tab}`, { rect_size: [BODY, 720] });

// Item panels and their grids (12-unit inset; columns are centred at runtime).
for (const [panel, grid] of [["EquipmentTab/EquipmentGridPanel", "EquipmentTab/EquipmentGridPanel/EquipmentGrid"],
                             ["GrowthItemsTab/StorageGridPanel", null]]) {
  b.patch(`${W}/${panel}`, { pos: [listX, PANEL_Y], rect_size: [listW, PANEL_H] });
  if (grid) b.patch(`${W}/${grid}`, { pos: [0, 0], rect_size: [listW - 24, PANEL_H - 24] });
}
b.patch(`${W}/GrowthItemsTab/GrowthItemScroll`, { pos: [listX, PANEL_Y], rect_size: [listW - 24, PANEL_H - 24] });

// One detail frame for every category.
const C = `${W}/EquipmentTab/CurrentPanel`, D = `${W}/GrowthItemsTab/GrowthItemTooltip`;
b.patch(C, { pos: [detailX, PANEL_Y], rect_size: [DETAIL_W, PANEL_H] });
b.patch(D, { pos: [detailX, PANEL_Y], rect_size: [DETAIL_W, PANEL_H] });
for (let i = 1; i <= 3; i++) {
  b.patch(`${C}/Engraving${i}`, { rect_size: [DETAIL_W - 48, 46], pos: [0, -60 - (i - 1) * 56] });
  b.patch(`${C}/Engraving${i}/Fill`, { pos: [-(DETAIL_W - 48) / 2 + 30, 0] });
  b.patch(`${C}/Engraving${i}/Label`, { pos: [16, 0], rect_size: [DETAIL_W - 140, 32] });
}
b.patch(`${C}/StatsScroll`, { rect_size: [DETAIL_W - 48, 180] });
b.patch(`${C}/StatsScroll/Body`, { rect_size: [DETAIL_W - 60, 180] });
// Name band identical in both frames: 28pt bold navy, 36 units below the top edge.
b.patch(`${C}/Title`, { pos: [0, PANEL_H / 2 - 52], rect_size: [DETAIL_W - 150, 44] });
b.patchComponent(D, T, { FontSize: 28, MaxSize: 28, FontStyle: 1, FontColor: navy, VerticalAlignment: 256,
  Padding: { left: 75, right: 75, top: 30, bottom: 0 }, ConstraintX: DETAIL_W - 150 });
b.patch(`${D}/DescText`, { rect_size: [DETAIL_W - 64, 260] });
b.patch(`${D}/UseActionButton`, { rect_size: [DETAIL_W - 48, 88] });

// Bottom action row inside the equipment frame: two equal buttons, 24-unit margins.
const btnW = (DETAIL_W - 48 - 16) / 2, rowY = PANEL_Y - PANEL_H / 2 + 24 + 44;
compact(`${W}/EquipmentTab/EngravingButton`, [detailX - btnW / 2 - 8, rowY], [btnW, 88]);
compact(`${W}/EquipmentTab/DismantleButton`, [detailX + btnW / 2 + 8, rowY], [btnW, 88]);
for (const leaf of ["ThemeLeafLeft", "ThemeLeafRight"]) {
  const p = `${W}/EquipmentTab/EngravingButton/${leaf}`;
  if (b.find(p)) {
    b.patch(p, { pos: [(leaf === "ThemeLeafLeft" ? -1 : 1) * (btnW * 2.5 / 2 - 70), 0] });
    b.patchComponent(p, U, { UIScale: { x: 2.5, y: 2.5, z: 1 }, Scale: { x: 2.5, y: 2.5, z: 1 } });
  }
}
// Equip/unequip keep their slot relative to the frame (they belong to the member picker flow).
for (const name of ["EquipButton", "UnequipButton"]) b.patch(`${W}/EquipmentTab/${name}`, { pos: [detailX - 61, -252] });

// Sync status line: legacy cream-on-brown text was unreadable on the ice-blue surface.
b.patchComponent(`${W}/StatusText`, T, { FontColor: slate, OutlineWidth: 0, FontSize: 20, MaxSize: 20, MinSize: 16 });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ listX, listW, detailX, tabW, rowY }));
