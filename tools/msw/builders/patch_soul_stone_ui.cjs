"use strict";
// Soul stones (2026-10-22) in ExpeditionMaintenanceUI. Re-running is idempotent and preserves existing UUIDs.
//  - Member overview: one red/blue/green soul stone slot under each equipment slot. The skill heading and
//    skill boxes move down to make room inside the same equipment surface.
//  - Warehouse: a seventh SOUL_STONE tab. Five tabs span the item list and two span the detail card, so the
//    list/detail panels stay aligned with the tab edges (warehouse_browse_builder.test.cjs).
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const U = "MOD.Core.UITransformComponent", B = "MOD.Core.ButtonComponent";
const W = "ScreenRoot/Window", A = W + "/CharacterTab/AvatarPanel";

function soulIcons() {
  // Each slot bakes its own color's stone so the empty slot already reads as that color.
  const lines = fs.readFileSync(path.join(root, "RootDesk/MyDesk/Data/Catalogs/SoulStoneRecipeData.csv"), "utf8")
    .replace(/^﻿/, "").split(/\r?\n/).filter(Boolean);
  const header = lines[0].split(",");
  const icons = {};
  for (const line of lines.slice(1)) {
    const cells = line.split(",");
    icons[cells[header.indexOf("color")]] = cells[header.indexOf("iconImageRuid")];
  }
  for (const color of ["RED", "BLUE", "GREEN"]) if (!icons[color]) throw new Error("SoulStoneRecipeData icon missing: " + color);
  return icons;
}

function copyComponent(b, from, to, type) {
  b.upsertComponent(to, type, structuredClone(b.getComponent(from, type)));
}

function applySoulStoneSlots(b) {
  const icons = soulIcons();
  const SLOT = 72, Y = 34;
  [["WEAPON", "RED"], ["ARMOR", "BLUE"], ["ACCESSORY", "GREEN"]].forEach(([equipment, color]) => {
    const source = `${A}/Equipment${equipment}`, p = `${A}/SoulStone${color}`;
    const x = b.getComponent(source, U).anchoredPosition.x;
    b.button(p, "", { pos: [x, Y], rect_size: [SLOT, SLOT] });
    copyComponent(b, source, p, S);
    copyComponent(b, source, p, B);
    b.patchComponent(p, T, { Text: "", FontColor: { r: 1, g: 1, b: 1, a: 0 } });
    b.sprite(p + "/Icon", { pos: [0, 0], rect_size: [56, 56], image_ruid: icons[color], sprite_type: 0, color: "#FFFFFF", raycast: false });
    // Maple item sprites carry their own pivot; AspectOnly pushes them off the slot.
    b.patchComponent(p + "/Icon", S, { PreserveSprite: 0 });
    b.text(p + "/Plus", "+", { pos: [18, -18], rect_size: [32, 32], size: 30, color: "#20385F", bold: true, raycast: false });
    b.patchComponent(p + "/Plus", T, { Font: "Maple", BestFit: false });
    b.patch(p + "/Icon", { display_order: 1 });
    b.patch(p + "/Plus", { display_order: 2 });
  });
  // The skill block keeps its order, sizes and gaps; only its top edge moves below the soul stone row.
  b.patch(A + "/SkillHeading", { pos: [500, -40] });
  b.patch(A + "/SkillBoxContainer", { pos: [500, -128] });
}

function applyWarehouseTabs(b) {
  const tabs = W + "/WarehouseTabs", source = tabs + "/SKILL_STONE", p = tabs + "/SOUL_STONE";
  b.button(p, "ui.warehouse.soul_stone", { pos: [0, 0], rect_size: [590, 220], is_localization_key: true });
  for (const type of [S, B, T]) copyComponent(b, source, p, type);
  const scale = b.getComponent(source, U);
  b.patchComponent(p, U, { UIScale: { ...scale.UIScale }, Scale: { ...scale.Scale } });
  b.patchComponent(p, T, { Text: "ui.warehouse.soul_stone", IsLocalizationKey: true });
  // Compact art at scale 0.4 (rect = 2.5x on-screen size), as in patch_warehouse_layout_blue_soft.cjs.
  // Integer widths keep the panel/tab edge equality exact: 5 x 188 + 4 x 10 = 980 and 2 x 236 + 12 = 484.
  const left = -738, detailLeft = 254;
  const listTabs = ["WEAPON", "ARMOR", "ACCESSORY", "CONSUMABLE", "MATERIAL"], detailTabs = ["SKILL_STONE", "SOUL_STONE"];
  // The transform is written directly: b.patch rescales rect_size by the existing UIScale.
  const place = (names, start, width, gap) => names.forEach((name, i) =>
    b.patchComponent(`${tabs}/${name}`, U, { anchoredPosition: { x: start + width / 2 + i * (width + gap), y: 0 },
      RectSize: { x: width * 2.5, y: 220 } }));
  place(listTabs, left, 188, 10);
  place(detailTabs, detailLeft, 236, 12);
}

module.exports = { applySoulStoneSlots, applyWarehouseTabs };
if (require.main === module) {
  const target = path.join(root, "ui", "ExpeditionMaintenanceUI" + String.fromCharCode(46) + "ui");
  const b = UIBuilder.read(target);
  applySoulStoneSlots(b);
  applyWarehouseTabs(b);
  b.write(target);
  console.log(JSON.stringify({ soulStones: ["RED", "BLUE", "GREEN"].map(c => b.getId(`${A}/SoulStone${c}`)),
    warehouseTab: b.getId(W + "/WarehouseTabs/SOUL_STONE") }));
}
