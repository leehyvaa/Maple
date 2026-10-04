"use strict";
// League entry (LeagueEntryUI) layout pass on the volume blue-sky parts:
// - back/home use the square button with icon art (they were blank legacy dark squares);
// - the rival panel takes the 120-unit gap beside the roster so its title and roster lines fit;
// - the selected-member card spans the panel height and its avatar/name/status/stars/stats/equipment
//   stack no longer overlaps (stars sat on the equipment line);
// - the roster grid is centred, and the auto-progress toggle uses the dispatch box/check marks.
// Usage: node tools/msw/builders/patch_league_entry_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "LeagueEntryUI" + ".ui");
const W = "ScreenRoot/Window", C = `${W}/ContentRoot`, M = `${C}/MyPanel`, D = `${M}/SelectedDetailPanel`, R = `${C}/RivalPanel`;
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const b = UIBuilder.read(FILE);
const has = (p) => !!b.find(p);
const top = (p, y, size, extra = {}) => b.patch(p, { anchor: "top-center", pivot: [0.5, 1], pos: [0, y], rect_size: size, ...extra });

// Square header buttons with icon art, matching expedition dispatch.
for (const [name, id, old] of [["BackButton", "icon-back", ["BackArrow", "Icon"]], ["DismissHomeButton", "icon-home", ["House", "Roof"]]]) {
  const p = `${W}/${name}`;
  b.patchComponent(p, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
  for (const child of old) if (has(`${p}/${child}`)) b.patch(`${p}/${child}`, { enable: false });
  if (!has(`${p}/ThemeIcon`)) b.sprite(`${p}/ThemeIcon`, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });
}

// Left header row: selection count on the left, team power right-aligned to the roster grid's edge.
b.patch(`${M}/SelectionText`, { rect_size: [440, 32] });
b.patch(`${M}/PowerText`, { anchor: "top-left", pivot: [1, 0.5], pos: [820, -54], rect_size: [340, 32] });
b.patchComponent(`${M}/PowerText`, T, { HorizontalAlignment: 4, VerticalAlignment: 512 });
b.patchComponent(`${M}/MemberScroll`, "script.RecycleScrollView", { ChildAlignmentType: 1, Padding: { x: 0, y: 10, z: 0, w: 10 } });

// Selected-member card: full panel height, one row per field.
b.patch(D, { pos: [402, -8], rect_size: [350, 510] });
top(`${D}/DetailAvatar`, -10, [145, 132]);
top(`${D}/NameLevelText`, -146, [322, 36]);
top(`${D}/StatusText`, -184, [322, 30]);
b.patch(`${D}/AbilityRating`, { pos: [0, 21] });
top(`${D}/StatsText`, -276, [322, 54]);
top(`${D}/EquipmentText`, -330, [322, 64]);
// Fixed sizes: best-fit shrank the multi-line status/equipment copy to an unreadable size.
for (const [p, size] of [["NameLevelText", 22], ["StatusText", 20], ["StatsText", 20], ["EquipmentText", 17]]) {
  b.patchComponent(`${D}/${p}`, T, { FontSize: size, MaxSize: size, MinSize: size, BestFit: false, FontColor: navy, OutlineWidth: 0 });
}

// Rival panel widened into the gap next to the roster panel.
b.patch(R, { pos: [610, 30], rect_size: [500, 536] });
b.patch(`${R}/Title`, { rect_size: [280, 40] });
b.patchComponent(`${R}/Title`, T, { FontSize: 24, MaxSize: 24, MinSize: 16, BestFit: true });
for (const p of ["TeamNameText", "Member1", "Member2", "Member3", "TeamListText"]) {
  const t = b.getComponent(`/ui/LeagueEntryUI/${R}/${p}`, "MOD.Core.UITransformComponent");
  b.patch(`${R}/${p}`, { rect_size: [460, t.RectSize.y] });
}

// Auto-progress toggle: box and check marks plus a label child, like the dispatch auto-explore toggle.
const auto = `${C}/AutoProgressButton`;
b.setComponentEnabled(auto, T, false);
if (!has(`${auto}/Box`)) b.text(`${auto}/Box`, "□", { pos: [-64, 0], rect_size: [46, 60], size: 40 });
if (!has(`${auto}/Check`)) b.text(`${auto}/Check`, "✓", { pos: [-64, 0], rect_size: [42, 56], size: 32 });
if (!has(`${auto}/Label`)) b.text(`${auto}/Label`, "ui.league.036", { pos: [24, 0], rect_size: [170, 60], size: 24 });
for (const p of ["Box", "Check", "Label"]) {
  b.patchComponent(`${auto}/${p}`, T, { FontColor: white, OutlineWidth: 0, HorizontalAlignment: 2, VerticalAlignment: 512 });
}
b.patchComponent(`${auto}/Label`, T, { Text: "ui.league.036", IsLocalizationKey: true, AllowAutomaticTranslation: true, Font: "Maple", FontStyle: 1, BestFit: true, MaxSize: 24, MinSize: 16 });
b.patch(`${auto}/Check`, { enable: false });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/LeagueEntryUI" }));
