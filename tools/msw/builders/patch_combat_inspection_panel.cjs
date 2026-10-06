"use strict";
// Dungeon combat detail panels (ExpeditionPresentationUI .../Inspection/Boss and /Selected), 2026-10-06 pass:
// - the "다른 스탯" page button sat over the first two right-hand stat cells; it now lives on the
//   "현재 스탯" section row, right-aligned, so the stat grid starts below it;
// - stats were two-line glossy pills (label over value). Each stat is now one flat row: muted label on the left,
//   bold value right-aligned, buff/debuff arrow at the far right (colour still from CombatInspectionPresenterLogic);
// - the full-width black page bar at the bottom became a small button on the "적용 효과" row, shown only when a
//   second skill/effect page exists (CombatInspectionPresenterLogic.Panel);
// - close/next-boss and page buttons use the light secondary skin with navy text instead of the black default.
// Usage: node tools/msw/builders/patch_combat_inspection_panel.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionPresentationUI" + ".ui");
const BASE = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", TR = "MOD.Core.UITransformComponent";
const asset = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const navy = { r: 0.094, g: 0.204, b: 0.329, a: 1 };
const muted = { r: 0.30, g: 0.38, b: 0.50, a: 1 };
const LEFT = { HorizontalAlignment: 1, VerticalAlignment: 512 };
const RIGHT = { HorizontalAlignment: 4, VerticalAlignment: 512 };
const b = UIBuilder.read(FILE);

// patch() rebuilds the transform and resets UIScale/Scale to 1; keep each entity's authored scale.
function place(p, anchor, x, y, w, h, pivot) {
  const t = b.getComponent(p, TR);
  if (!t) throw new Error("missing " + p);
  const uiScale = { ...t.UIScale }, scale = { ...t.Scale };
  b.patch(p, { anchor, pivot, pos: [x, y], rect_size: [w, h] });
  b.patchComponent(p, TR, { UIScale: uiScale, Scale: scale });
}
const topLeft = (p, x, y, w, h) => place(p, "top-left", x, y, w, h, [0, 1]);
const topRight = (p, x, y, w, h) => place(p, "top-right", x, y, w, h, [1, 1]);
const text = (p, fields) => b.patchComponent(p, T, { Font: "Maple", OutlineWidth: 0, ...fields });
// UI.BLUE_BUTTON_SAFE.SECONDARY: the 64x72 / 28px-border copy of button-secondary. The 40px-border original
// smears a vertical seam at these 44~60px heights (no SlicedButtonPresentationLogic pass runs on the board).
const SAFE_SECONDARY = "7f63a8c392644f75bf670122c4e99292";
// Fixed small controls use complete artwork; the board has no slice compensation pass.
const lightButton = (p, size) => {
  b.patchComponent(p, S, { ImageRUID: { DataId: SAFE_SECONDARY }, Type: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
  text(p, { FontColor: navy, FontStyle: 1, FontSize: size, BestFit: true, MaxSize: size, MinSize: 14, HorizontalAlignment: 2, VerticalAlignment: 512 });
};

for (const name of ["Boss", "Selected"]) {
  const P = `${BASE}/${name}`;
  if (!b.find(P)) throw new Error("missing panel " + P);
  // Header: title and the close / next-boss action.
  topLeft(`${P}/Title`, 20, -18, 300, 40);
  text(`${P}/Title`, { FontSize: 28, FontStyle: 1, FontColor: navy, ...LEFT });
  topRight(`${P}/Action`, -14, -16, 104, 56);
  lightButton(`${P}/Action`, 22);

  // Identity: portrait card, name, HP/MP.
  topLeft(`${P}/Portrait`, 20, -72, 96, 96);
  b.patchComponent(`${P}/Portrait`, S, { ImageRUID: { DataId: asset["panel-inset"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
  topLeft(`${P}/Name`, 130, -76, 330, 40);
  text(`${P}/Name`, { FontSize: 26, FontStyle: 1, FontColor: navy, BestFit: true, MaxSize: 26, MinSize: 16, ...LEFT });
  topLeft(`${P}/Vitals`, 130, -118, 330, 52);
  text(`${P}/Vitals`, { FontSize: 21, FontColor: muted, ...LEFT, VerticalAlignment: 256 });

  // "현재 스탯" section row with the stat page toggle at its right end.
  topLeft(`${P}/Stats`, 20, -186, 280, 44);
  text(`${P}/Stats`, { FontSize: 22, FontStyle: 1, FontColor: navy, BestFit: true, MaxSize: 22, MinSize: 14, ...LEFT });
  topRight(`${P}/StatsNext`, -14, -182, 132, 56);
  lightButton(`${P}/StatsNext`, 20);

  // Stat grid: 2 columns x 5 rows of one-line rows.
  const W = 214, H = 38, PITCH = 42, X = [20, 246], TOP = -240;
  for (let index = 1; index <= 10; index++) {
    const row = `${P}/StatRow${index}`;
    const column = (index - 1) % 2, line = Math.floor((index - 1) / 2);
    topLeft(row, X[column], TOP - line * PITCH, W, H);
    b.patchComponent(row, S, { ImageRUID: { DataId: asset["panel-row-ivory"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
    place(`${row}/Label`, "middle-left", 12, 0, 118, H, [0, 0.5]);
    text(`${row}/Label`, { FontSize: 19, FontColor: muted, BestFit: true, MaxSize: 19, MinSize: 13, ...LEFT });
    place(`${row}/Value`, "middle-right", -28, 0, 100, H, [1, 0.5]);
    text(`${row}/Value`, { FontSize: 22, FontStyle: 1, BestFit: true, MaxSize: 22, MinSize: 14, ...RIGHT });
    place(`${row}/Direction`, "middle-right", -10, 0, 12, 16, [1, 0.5]);
  }

  // Skills.
  topLeft(`${P}/SkillsLabel`, 20, -462, 280, 32);
  text(`${P}/SkillsLabel`, { FontSize: 22, FontStyle: 1, FontColor: navy, ...LEFT });
  for (let index = 1; index <= 6; index++) topLeft(`${P}/Skill${index}`, 24 + (index - 1) * 74, -500, 52, 52);

  // Effects with the (rare) second-page button on the same row.
  topLeft(`${P}/EffectsLabel`, 20, -566, 220, 32);
  text(`${P}/EffectsLabel`, { FontSize: 22, FontStyle: 1, FontColor: navy, ...LEFT });
  topRight(`${P}/Page`, -14, -556, 180, 56);
  lightButton(`${P}/Page`, 18);
  for (let index = 1; index <= 12; index++) {
    const column = (index - 1) % 6, line = Math.floor((index - 1) / 6);
    topLeft(`${P}/Slot${index}`, 28 + column * 74, -608 - line * 52, 44, 44);
  }
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionPresentationUI", panels: ["Boss", "Selected"] }));
