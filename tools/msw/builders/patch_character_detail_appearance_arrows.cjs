"use strict";

const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

const UI_PATH = "ui/CharacterDetailUI.ui";
const b = UIBuilder.read(UI_PATH);
const ROWS = [
  "HairPartRow",
  "FacePartRow",
  "CapRow",
  "CapeRow",
  "CoatRow",
  "LongcoatRow",
  "PantsRow",
  "GloveRow",
  "ShoesRow",
  "WingPartRow",
];

function patchArrow(path, label) {
  b.patch(path, { display_order: 4 });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    ImageRUID: { DataId: R.secondary },
    Color: { r: 1, g: 1, b: 1, a: 1 },
    Type: 1,
    RaycastTarget: true,
    Enable: true,
  });
  b.patchComponent(path, "MOD.Core.ButtonComponent", {
    Transition: 1,
    Enable: true,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Text: label,
    Font: "Maple",
    FontStyle: 1,
    FontSize: 28,
    BestFit: true,
    MinSize: 22,
    MaxSize: 28,
    HorizontalAlignment: 2,
    VerticalAlignment: 512,
    FontColor: { r: 1, g: 0.945, b: 0.784, a: 1 },
    OutlineWidth: 1,
    OutlineColor: { r: 0.29, g: 0.18, b: 0.09, a: 1 },
    Enable: true,
  });
}

for (const row of ROWS) {
  const base = `ScreenRoot/Window/Right/${row}`;
  patchArrow(`${base}/Prev`, "<");
  patchArrow(`${base}/Next`, ">");
}

const validation = b.validate();
const errors = validation.filter((finding) => finding.severity === "error");
const warnings = validation.filter((finding) => finding.severity === "warning");
if (errors.length > 0) {
  throw new Error(`CharacterDetailUI validation failed: ${errors.map((finding) => finding.message).join(" | ")}`);
}

b.write(UI_PATH, { lint: true, strict: true, lint_verbose: true });
console.log(JSON.stringify({
  output: UI_PATH,
  patchedButtons: ROWS.length * 2,
  errors: errors.length,
  warnings: warnings.length,
}));
