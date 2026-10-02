"use strict";
// Magic engraving (MagicEngravingUI) layout fixes:
// - equipment tiles: ItemGradePresentationLogic paints the grade stripe over the bottom ~15% of the tile,
//   which is where the slot/level label sat, so the text was covered. Tiles grow to 120x150 and stack
//   stripe (bottom) / label / icon so nothing overlaps; the optimization badge moves to the top-left corner;
// - the grid scrollbar uses the thin warehouse style instead of the flat grey default;
// - the meso balance is centred vertically in the header strip, and the selected-item stats text gets the
//   same inset as the item icon;
// - the effect-change/refine view text fits its boxes (see the ActionPanel block).
// Usage: node tools/msw/builders/patch_magic_engraving_layout.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "MagicEngravingUI" + ".ui");
const W = "ScreenRoot/Window", G = `${W}/EquipmentPanel/EquipmentGrid`, I = `${G}/ItemTemplate`;
const T = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);

b.patchComponent(G, "MOD.Core.GridViewComponent", {
  CellSize: { x: 120, y: 150 },
  ScrollBarThickness: 8, ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 }, ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.6, a: 0.35 },
});
b.patch(I, { rect_size: [120, 150] });
b.patch(`${I}/Icon`, { pos: [0, 27], rect_size: [84, 84] });
b.patch(`${I}/LevelSlotText`, { anchor: "bottom-center", pivot: [0.5, 0], pos: [0, 30], rect_size: [112, 24] });
b.patchComponent(`${I}/LevelSlotText`, T, { FontSize: 16, MaxSize: 16, MinSize: 12, BestFit: true });
b.patch(`${I}/OptimizationBadge`, { anchor: "top-left", pivot: [0.5, 0.5], pos: [20, -20] });

b.patch(`${W}/MesoBalanceText`, { anchor: "top-left", pivot: [0, 0.5], pos: [40, -42], rect_size: [320, 36] });
b.patchComponent(`${W}/MesoBalanceText`, T, { VerticalAlignment: 512 });
b.patch(`${W}/DetailPanel/StatSection/EquipmentIcon`, { pos: [28, -20] });
b.patch(`${W}/DetailPanel/StatSection/EquipmentName`, { pos: [113, -20] });
b.patch(`${W}/DetailPanel/StatSection/EquipmentSlot`, { pos: [113, -54] });
b.patch(`${W}/DetailPanel/StatSection/EquipmentStats`, { pos: [28, -100], rect_size: [608, 86] });

// Effect change / refine view (playtest 2026-10-02: "각인 UI text 겹침"): the socket summary sat on a dark
// strip in navy (unreadable), and the rate table, option pool and scroll/stone descriptions were fixed 20-22pt
// truncating text, so long option lists ran past the box. The summary moves onto the light row art and every
// long line shrinks to fit its box.
const fs = require("node:fs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const art = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));
const A = `${W}/ActionPanel`;
b.patchComponent(`${A}/CurrentSocketSummary`, "MOD.Core.SpriteGUIRendererComponent",
  { ImageRUID: { DataId: art["panel-row"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
const fit = (p, max, min = 13) => b.patchComponent(p, T, { BestFit: true, MaxSize: max, MinSize: min });
fit(`${A}/CurrentSocketSummary/Text`, 20, 14);
fit(`${A}/RateInfoPanel/RateTableText`, 20);
b.patch(`${A}/RateInfoPanel/PoolText`, { rect_size: [624, 76] });
fit(`${A}/RateInfoPanel/PoolText`, 20);
for (const g of ["OptionChangeGroup/SelectedScrollName", "RefineGroup/StoneCountText"]) fit(`${A}/${g}`, 21, 15);
for (const g of ["OptionChangeGroup/SelectedScrollDesc", "RefineGroup/StoneDescText"]) {
  b.patch(`${A}/${g}`, { rect_size: [500, 60] });
  fit(`${A}/${g}`, 20);
}
fit(`${A}/RefineGroup/ProtectLabel`, 22, 15);
fit(`${A}/RefineGroup/ProtectHelpText`, 17, 12);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/MagicEngravingUI" }));
