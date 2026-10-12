"use strict";
// Dungeon dispatch (ExpeditionDispatchUI) frames share one vertical band inside the 1460x640
// Content panel: the dungeon-info card (DUNGEON step) and the squad-analysis card (MEMBERS step)
// are 450x600, inset 20 units from the panel's top, bottom and right edge, so neither spills over
// the header or the footer buttons. The guide line sits inside the panel above the dungeon rows,
// and the members toolbar / roster share the analysis card's top and bottom edges. Footer buttons
// are 80 tall and line up with the panel's outer columns.
// Usage: node tools/msw/builders/patch_dispatch_layout_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionDispatchUI" + ".ui");
const C = "ScreenRoot/Window/Content";
const D = `${C}/DungeonStep`, M = `${C}/MembersStep`, F = `${C}/Footer`;
const U = "MOD.Core.UITransformComponent", T = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);
const abs = (p) => `/ui/ExpeditionDispatchUI/${p}`;

// patch() rebuilds the transform and resets the scale, so the previous scale is restored.
// getComponent returns the live transform that patch() clears and refills, so copy the scale first.
function move(p, pos, size) {
  const t = b.getComponent(abs(p), U) || {};
  const scale = { ...(t.UIScale || { x: 1, y: 1, z: 1 }) };
  const patch = { pos };
  if (size) patch.rect_size = size;
  b.patch(p, patch);
  b.patchComponent(p, U, { UIScale: scale, Scale: { ...scale } });
}
function y(p) { return ((b.getComponent(abs(p), U) || {}).anchoredPosition || { y: 0 }).y; }
function x(p) { return ((b.getComponent(abs(p), U) || {}).anchoredPosition || { x: 0 }).x; }

// DUNGEON step: guide inside the panel, five grade + dungeon rows centred below it.
move(`${D}/Guide`, [-235, -36], [560, 44]);
// The selected dungeon swaps the panel for scenic art; an ivory pill keeps the guide legible.
const manifest = require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"));
const ivory = manifest.assets.find(a => a.id === "panel-row-ivory").ruid;
b.patchComponent(`${D}/Guide`, "MOD.Core.SpriteGUIRendererComponent", { ImageRUID: { DataId: ivory }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 0.9 } });
b.patchComponent(`${D}/Guide`, T, { FontSize: 26, MaxSize: 26, MinSize: 18, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });
const rowsY = [190, 86, -18, -122, -226];
["LowerButton", "IntermediateButton", "UpperButton", "HighestButton", "MutationButton"].forEach((name, i) => move(`${D}/${name}`, [-620, rowsY[i]]));
for (let i = 1; i <= 5; i++) move(`${D}/Dungeon${i}Button`, [-140, rowsY[i - 1]]);

// Dungeon-info card: 450x600, children re-spaced for the shorter card.
const I = `${D}/DungeonInfo`;
move(I, [485, 0], [450, 600]);
move(`${I}/Title`, [0, 262], [420, 40]);
move(`${I}/Boss`, [0, 178]);
b.patch(`${I}/BossName`, { enable: false });
const monsterRows = [16, -40, -96], monsterCols = [-156, -52, 52, 156];
for (let i = 1; i <= 12; i++) move(`${I}/Monster${i}`, [monsterCols[(i - 1) % 4], monsterRows[Math.floor((i - 1) / 4)]]);
move(`${I}/Description`, [0, -170], [414, 76]);
b.patchComponent(`${I}/Description`, T, { FontSize: 20, MaxSize: 20, MinSize: 14, BestFit: true });
move(`${I}/EditDifficultyButton`, [0, -248], [300, 76]);

// MEMBERS step: analysis card matches the dungeon card; toolbar top and roster bottom meet its edges.
const A = `${M}/SquadAnalysis`;
// Children are rescaled only from the authored 620-tall card, so reruns stay idempotent.
const scaleY = 300 / 310;
const authored = (b.getComponent(abs(A), U) || {}).RectSize?.y === 620;
for (const e of authored ? b.listEntities() : []) {
  const rel = e.path.split("/").slice(3).join("/");
  if (!rel.startsWith(`${A}/`) || rel.split("/").length !== A.split("/").length + 1) continue;
  move(rel, [x(rel), Math.round(y(rel) * scaleY)]);
}
move(A, [485, 0], [450, 600]);
// Equipment button sits above the hint line (hint spans -284..-248).
move(`${A}/Equipment`, [0, -204], [390, 80]);
move(`${M}/Toolbar`, [-238, 252], [944, 96]);
move(`${M}/SelectionText`, [-238, 182]);
move(`${M}/MemberScroll`, [-238, -70], [944, 460]);
move(`${M}/SquadPower`, [485, 262]);

// Footer: 80-tall buttons, 16 units above the window's bottom edge.
move(F, [0, -364]);
move(`${F}/StatusText`, [0, 0]);
for (const name of ["HistoryButton", "AutoExploreToggle", "ConfirmMembersButton"]) {
  const p = `${F}/${name}`;
  const t = b.getComponent(abs(p), U);
  move(p, [t.anchoredPosition.x, 0], [t.RectSize.x, 80]);
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI" }));
