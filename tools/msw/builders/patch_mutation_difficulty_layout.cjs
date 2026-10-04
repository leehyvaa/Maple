"use strict";
// Mutation dungeon difficulty editor layout (2026-10-03 UI pass). The 860x750 window packed 17 options into
// 36-52 high buttons; the 90-100 wide stat buttons wrapped "+100%(3)" onto two lines and every target was
// below the 88 touch minimum. The window becomes 1600x900 with two light wells under the header:
//   left  - monster tier (4), environment hazards (3), rival squad (1)
//   right - defence / magic resistance / attack rows (label + 4 levels)
// with the score summary and Cancel / Apply underneath. All options are 88 high. Selection colours come from
// MutationDifficultyEditUILogic.SetButtonState (accent/secondary parts). Idempotent.
// Usage: node tools/msw/builders/patch_mutation_difficulty_layout.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { orderedChildren } = require("./lib/ui_display_order.cjs");

const FILE = path.join(root, "ui", "MutationDifficultyEditUI" + ".ui");
const W = "ScreenRoot/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const LEFT = -395, RIGHT = 395;

function applyMutationDifficultyLayout(b) {
  const at = (p, pos, size, anchor = "middle-center") => patchAuthoredLayout(b, `${W}${p ? "/" + p : ""}`, { anchor, pivot: [0.5, 0.5], pos, rect_size: size });
  const ink = (p, size, color, extra = {}) => b.patchComponent(`${W}/${p}`, T, { FontSize: size, FontColor: color, OutlineWidth: 0, ...extra });

  patchAuthoredLayout(b, W, { rect_size: [1600, 900] });
  patchAuthoredLayout(b, `${W}/BlueSkyHeader`, { anchor: "top-center", pivot: [0.5, 1], pos: [0, -6], rect_size: [1588, 72] });
  patchAuthoredLayout(b, `${W}/Title`, { anchor: "top-center", pivot: [0.5, 0.5], pos: [0, -42], rect_size: [1000, 48] });
  patchAuthoredLayout(b, `${W}/CloseButton`, { anchor: "top-right", pivot: [0.5, 0.5], pos: [-52, -42], rect_size: [88, 88] });
  patchAuthoredLayout(b, `${W}/CloseButton/ThemeCloseIcon`, { rect_size: [52, 52] });

  // Two light wells hold the option groups; they draw right after the header strip.
  for (const [name, x] of [["LeftWell", LEFT], ["RightWell", RIGHT]]) {
    const p = `${W}/${name}`;
    if (!b.find(p)) b.sprite(p, { image_ruid: r["panel-content"], sprite_type: 1, color: "#FFFFFF", pos: [x, 110], rect_size: [740, 500], raycast: false });
    at(name, [x, 110], [740, 500]);
    b.patchComponent(p, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white, RaycastTarget: false });
  }
  const kids = orderedChildren(b, `/ui/MutationDifficultyEditUI/${W}`).filter(n => !["BlueSkyHeader", "LeftWell", "RightWell"].includes(n));
  ["BlueSkyHeader", "LeftWell", "RightWell", ...kids].forEach((n, i) => b.patch(`${W}/${n}`, { display_order: i }));

  // Section headings: left-aligned bold navy across the well width.
  for (const [name, x, y] of [["TierLabel", LEFT, 325], ["HazardLabel", LEFT, 170], ["RivalLabel", LEFT, 15], ["StatLabel", RIGHT, 325]]) {
    at(name, [x, y], [700, 36]);
    ink(name, 24, navy, { FontStyle: 1, HorizontalAlignment: 1, VerticalAlignment: 512, BestFit: false });
  }
  const option = (name, pos, w, fit = false) => {
    at(name, pos, [w, 88]);
    ink(name, 24, white, fit ? { BestFit: true, MinSize: 18, MaxSize: 24 } : { BestFit: false });
  };
  ["TierLowerBtn", "TierMidBtn", "TierUpperBtn", "TierHighestBtn"].forEach((n, i) => option(n, [LEFT + [-267, -89, 89, 267][i], 258], 166, true));
  ["SupplyShortageBtn", "TrapOverloadBtn", "RecoveryReductionBtn"].forEach((n, i) => option(n, [LEFT + [-237, 0, 237][i], 103], 226, true));
  option("RivalBuffBtn", [LEFT, -52], 700, true);

  // Stat rows: a 140-wide label then four 132-wide levels on a 140 pitch.
  for (const [key, y] of [["Def", 258], ["Res", 158], ["Atk", 58]]) {
    at(`${key}Label`, [115, y], [140, 88]);
    ink(`${key}Label`, 24, navy, { FontStyle: 1, HorizontalAlignment: 2, VerticalAlignment: 512, BestFit: false });
    for (let i = 0; i < 4; i++) option(`${key}Btn${i}`, [261 + 140 * i, y], 132, true);
  }

  at("SummaryScoreText", [0, -185], [1400, 40]);
  ink("SummaryScoreText", 28, navy, { FontStyle: 1, HorizontalAlignment: 2, VerticalAlignment: 512 });
  at("SummaryBuffText", [0, -232], [1400, 36]);
  ink("SummaryBuffText", 24, navy, { FontStyle: 0, HorizontalAlignment: 2, VerticalAlignment: 512 });
  option("CancelButton", [-170, -345], 300);
  option("ApplyButton", [170, -345], 300);
  b.patchComponent(`${W}/ApplyButton`, S, { ImageRUID: { DataId: r["button-primary-safe"] }, Type: 1, Color: white });
  return b;
}

module.exports = { applyMutationDifficultyLayout };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyMutationDifficultyLayout(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/MutationDifficultyEditUI", window: [1600, 900] }));
}
