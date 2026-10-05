"use strict";
// Skill loadout popup: icon slot cards on the left, a current → new comparison card,
// icon candidate rows and a single bottom action bar on the right.
// SkillLoadoutUI is a shared group: this file holds the original (dungeon) skin and
// HubThemeCatalogLogic carries the hub values, so rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards. Bound entities keep their UUIDs; only children are added.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/SkillLoadoutUI.ui");
const W = "ScreenRoot/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const light = { r: 0.94, g: 0.93, b: 0.89, a: 1 };
const H = { left: 1, center: 2 }, V = { top: 256, middle: 512 };

const b = UIBuilder.read(FILE);

function place(p, pos, size, extra = {}) {
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size, ...extra });
}

function style(p, { size, color, bold = false, h = H.center, v = V.middle, overflow = 1, pad, fit = false }) {
  const patch = { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: h,
    VerticalAlignment: v, Overflow: overflow, BestFit: fit, MinSize: Math.min(16, size), MaxSize: size, OutlineWidth: 0 };
  if (pad) patch.Padding = pad;
  b.patchComponent(p, T, patch);
}

// Added parts are created once and patched afterwards so localization flags survive reruns.
function sprite(p, id, pos, size, { type = 0, alpha = 1, anchor = "middle-center", pivot = [0.5, 0.5], flip = false } = {}) {
  if (b.find(p)) b.patch(p, { anchor, pivot, pos, rect_size: size });
  else b.sprite(p, { image_ruid: r[id], sprite_type: type, color: "#FFFFFF", alpha, pos, rect_size: size, raycast: false, anchor, pivot });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, RaycastTarget: false, FlipX: flip });
}

function label(p, text, pos, size, opts) {
  if (b.find(p)) place(p, pos, size);
  else b.text(p, text, { pos, rect_size: size, size: opts.size });
  style(p, opts);
  b.patchComponent(p, S, { RaycastTarget: false });
}

// Left: six slot cards with the equipped skill's icon.
label(`${W}/SlotHeading`, "장착 슬롯", [-376, 340], [456, 36], { size: 22, color: light, bold: true, h: H.left });
for (let i = 1; i <= 6; i++) {
  const slot = `${W}/Slot${i}`;
  place(slot, [-376, 280 - (i - 1) * 102], [456, 92]);
  style(slot, { size: 22, color: { r: 1, g: 1, b: 1, a: 1 }, h: H.left, overflow: 1, pad: { left: 104, right: 18, top: 0, bottom: 0 } });
  sprite(`${slot}/SkillIcon`, "icon-skill", [56, 0], [66, 66], { anchor: "middle-left", pivot: [0.5, 0.5] });
}

// Right top: current skill → chosen skill.
const C = `${W}/ComparePanel`;
sprite(C, "panel-row", [262, 262], [690, 160], { type: 1 });
for (const [side, x] of [["From", -170], ["To", 170]]) {
  sprite(`${C}/${side}Icon`, "icon-skill", [x - 112, 0], [84, 84]);
  label(`${C}/${side}Caption`, side === "From" ? "현재 스킬" : "바꿀 스킬", [x + 40, 26], [210, 28], { size: 18, color: slate, h: H.left });
  label(`${C}/${side}Name`, "", [x + 40, -12], [210, 44], { size: 23, color: navy, bold: true, h: H.left, fit: true });
}
sprite(`${C}/Arrow`, "icon-back", [0, 0], [44, 44], { flip: true });
place(`${W}/Detail`, [262, 98], [690, 136]);
style(`${W}/Detail`, { size: 20, color: light, h: H.left, v: V.top, overflow: 2, fit: true });

// Right middle: candidate rows with paging on the heading line.
place(`${W}/StoneHeading`, [148, 14], [480, 40]);
style(`${W}/StoneHeading`, { size: 21, color: light, bold: true, h: H.left, fit: true });
place(`${W}/Previous`, [432, 14], [76, 52]);
place(`${W}/Page`, [496, 14], [52, 40]);
place(`${W}/Next`, [568, 14], [76, 52]);
for (const n of ["Previous", "Next"]) style(`${W}/${n}`, { size: 18, color: { r: 1, g: 1, b: 1, a: 1 }, bold: true });
style(`${W}/Page`, { size: 20, color: light });
for (let i = 1; i <= 4; i++) {
  const row = `${W}/Stone${i}`;
  place(row, [262, -50 - (i - 1) * 88], [690, 80]);
  style(row, { size: 22, color: { r: 1, g: 1, b: 1, a: 1 }, h: H.left, pad: { left: 96, right: 18, top: 0, bottom: 0 } });
  b.patch(`${row}/Icon`, { anchor: "middle-left", pivot: [0, 0.5], pos: [16, 0], rect_size: [64, 64] });
  sprite(`${row}/SkillIcon`, "icon-skill", [48, 0], [60, 60], { anchor: "middle-left", pivot: [0.5, 0.5] });
}

// Bottom bar: guidance on the left, the single action on the right.
place(`${W}/Status`, [-176, -404], [880, 66]);
style(`${W}/Status`, { size: 20, color: light, h: H.left, overflow: 2, fit: true });
place(`${W}/Apply`, [452, -404], [300, 76]);
b.patchComponent(`${W}/Apply`, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
style(`${W}/Apply`, { size: 24, color: { r: 1, g: 1, b: 1, a: 1 }, bold: true, pad: { left: 12, right: 12, top: 0, bottom: 0 } });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillLoadoutUI.ui", entities: b.listEntities().length }));
