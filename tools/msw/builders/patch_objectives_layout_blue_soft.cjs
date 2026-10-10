"use strict";
// Missions & achievements: header flush with the window, symmetric 28-unit gutters,
// mission rows whose icon/text/buttons sit inside the row, rewards as item icon + xN
// (Icon1..3 / Amount1..3, filled by QuestAchievementUILogic.RenderRewardIcons) and an
// achievement summary card (trophy, claimed count, progress bar, short hint).
// Window space is 1480x800 (scaled to the M popup by UILargeScreenLayoutLogic).
// Bound UUIDs are kept; new children are addressed by name from the logic.
// Usage: node tools/msw/builders/patch_objectives_layout_blue_soft.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui", "QuestAchievementUI" + ".ui");
const W = "ScreenRoot/SafeArea/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.3, g: 0.4, b: 0.54, a: 1 }, white = { r: 1, g: 1, b: 1, a: 1 };
const unit = { x: 1, y: 1, z: 1 };
const LEFT = 1, CENTER = 2, MIDDLE = 512;

const b = UIBuilder.read(FILE);

function place(p, pos, size, anchor = "middle-center", pivot = [0.5, 0.5]) {
  b.patch(p, { anchor, pivot, pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}
function style(p, size, color, { bold = false, align = CENTER, fit = false } = {}) {
  b.patchComponent(p, T, { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0,
    HorizontalAlignment: align, VerticalAlignment: MIDDLE, BestFit: fit, MinSize: Math.min(14, size), MaxSize: size,
    Overflow: 0, OutlineWidth: 0 });
}
function ensureSprite(p, ruid, pos, size, opts = {}) {
  if (!b.find(p)) b.sprite(p, { image_ruid: ruid, sprite_type: opts.type ?? 0, color: "#FFFFFF", pos, rect_size: size, raycast: false });
  place(p, pos, size, opts.anchor, opts.pivot);
  b.patchComponent(p, S, { ImageRUID: { DataId: ruid }, RaycastTarget: false, Type: opts.type ?? 0 });
}
function ensureText(p, pos, size, fontSize, color, opts = {}) {
  if (!b.find(p)) b.text(p, "", { pos, rect_size: size, size: fontSize });
  place(p, pos, size, opts.anchor, opts.pivot);
  style(p, fontSize, color, opts);
}
// Up to three reward icons with their amount under each icon; the logic lays them out.
function rewardSlots(p, iconSize, iconY, amountY, amountSize) {
  for (let i = 1; i <= 3; i++) {
    ensureSprite(`${p}/Icon${i}`, r["icon-chest"], [0, iconY], [iconSize, iconSize]);
    b.patchComponent(`${p}/Icon${i}`, S, { PreserveAspect: true });
    ensureText(`${p}/Amount${i}`, [0, amountY], [100, 24], amountSize, navy, { bold: true, fit: true });
  }
}

// Header spans the whole window and sits flush with its top edge.
ensureSprite(`${W}/ThemeHeader`, r["header-blue"], [0, 348], [1480, 104]);
if (b.find(`${W}/ThemeHeader/ThemeLeaf`)) b.remove(`${W}/ThemeHeader/ThemeLeaf`);
place(`${W}/Title`, [-500, 348], [420, 64]);
style(`${W}/Title`, 38, white, { bold: true, align: LEFT });
place(`${W}/QuestTab`, [92, 348], [250, 84]);
place(`${W}/AchievementTab`, [362, 348], [250, 84]);
b.patch(`${W}/CloseButton`, { pos: [-56, -52] });

// Body: symmetric 28-unit gutters, 20-unit gaps, footer row on the same edges.
const panelY = -3, panelH = 558, sideW = 320, sideX = -552, listW = 1084, listX = 170;
for (const p of ["DailyPanel", "AchievementSummary"]) place(`${W}/${p}`, [sideX, panelY], [sideW, panelH]);
place(`${W}/ObjectiveList`, [listX, panelY], [listW, panelH]);
b.patchComponent(`${W}/ObjectiveList`, "script.RecycleScrollView", { Padding: { x: 14, y: 12, z: 14, w: 12 } });
place(`${W}/StatusText`, [-182, -346], [1060, 56]);
style(`${W}/StatusText`, 22, slate, { align: LEFT, fit: true });
place(`${W}/ClaimAllButton`, [552, -346], [320, 84]);

// Mission row: left column (icon, title, description, gauge + count), right reward and claim.
const R = `${W}/ObjectiveList/ItemTemplate`;
place(R, [0, 0], [listW - 28, 112]);
b.patchComponent(R, S, { ImageRUID: { DataId: r["panel-row"] }, Type: 1 });
ensureSprite(`${R}/ThemeIcon`, r["icon-mission"], [64, 0], [64, 64], { anchor: "middle-left" });
ensureText(`${R}/Title`, [116, 24], [500, 38], 26, navy, { anchor: "middle-left", pivot: [0, 0.5], bold: true, align: LEFT });
ensureText(`${R}/Description`, [116, -6], [500, 28], 20, slate, { anchor: "middle-left", pivot: [0, 0.5], align: LEFT });
place(`${R}/Gauge`, [116, -34], [380, 14], "middle-left", [0, 0.5]);
ensureText(`${R}/Progress`, [508, -34], [110, 24], 18, slate, { anchor: "middle-left", pivot: [0, 0.5], bold: true, align: LEFT });
place(`${R}/Reward`, [-300, 0], [200, 84], "middle-right");
b.patchComponent(`${R}/Reward`, S, { ImageRUID: { DataId: r["panel-row-ivory"] }, Type: 0 });
style(`${R}/Reward`, 24, navy, { bold: true });
rewardSlots(`${R}/Reward`, 40, 10, -26, 17);
place(`${R}/Claim`, [-104, 0], [176, 80], "middle-right");
style(`${R}/Claim`, 24, white, { bold: true, fit: true });

// Activity milestones: points label + reward icons on the left, claim on the right.
place(`${W}/DailyPanel/Heading`, [0, 238], [280, 36]);
style(`${W}/DailyPanel/Heading`, 26, navy, { bold: true });
place(`${W}/DailyPanel/Score`, [0, 196], [280, 44]);
style(`${W}/DailyPanel/Score`, 34, navy, { bold: true });
for (let i = 1; i <= 4; i++) {
  const m = `${W}/DailyPanel/Milestone${i}`;
  place(m, [0, 118 - (i - 1) * 112], [288, 102]);
  b.patchComponent(m, S, { ImageRUID: { DataId: r["panel-row"] }, Type: 1 });
  place(`${m}/Reward`, [-48, 0], [168, 86]);
  b.patchComponent(`${m}/Reward`, S, { ImageRUID: { DataId: r["panel-row-ivory"] }, Type: 0 });
  b.patchComponent(`${m}/Reward`, T, { Text: "" });
  if (b.find(`${m}/Reward/ThemeCoin`)) b.patch(`${m}/Reward/ThemeCoin`, { enable: false });
  ensureText(`${m}/Reward/Points`, [-44, 0], [76, 36], 23, navy, { bold: true });
  rewardSlots(`${m}/Reward`, 44, 10, -26, 17);
  place(`${m}/Claim`, [88, 0], [92, 76]);
  style(`${m}/Claim`, 20, white, { bold: true, fit: true });
}

// Achievement summary card: trophy, caption, big count, progress bar, hint.
const A = `${W}/AchievementSummary`;
ensureSprite(`${A}/ThemeTrophy`, r["icon-trophy"], [0, 176], [112, 112]);
b.patchComponent(`${A}/ThemeTrophy`, S, { PreserveAspect: true });
ensureText(`${A}/Caption`, [0, 92], [280, 32], 22, slate, { bold: true });
ensureText(`${A}/Count`, [0, 46], [280, 56], 44, navy, { bold: true });
ensureSprite(`${A}/Bar`, r["bar-track"], [0, -4], [256, 22]);
ensureSprite(`${A}/Bar/Fill`, r["bar-mint"], [3, 0], [0, 16], { anchor: "middle-left", pivot: [0, 0.5] });
ensureText(`${A}/Percent`, [0, -36], [256, 28], 20, slate, { bold: true });
place(`${A}/Text`, [0, -120], [272, 120]);
style(`${A}/Text`, 19, slate, { fit: true });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/QuestAchievementUI" }));
