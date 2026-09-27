"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const A = "ScreenRoot/Window/AppearanceLayout";
const T = "MOD.Core.TextGUIRendererComponent";
const CONTROLS = [...Array.from({ length: 10 }, (_, i) => `Part${i}`),
  "Current", "After", "RemoveLongcoat", "Reset", "PreviousPage", "NextPage", "Shop", "Cancel", "Save"];
function applyAppearanceTouchLayout(b) {
  // Two columns preserve all ten categories inside the existing left surface.
  for (let i = 0; i < 10; i++) {
    const p = `${A}/Part${i}`;
    patchAuthoredLayout(b, p, { pos: [-799 + (i % 2) * 128, 280 - Math.floor(i / 2) * 104], rect_size: [112, 88] });
    patchAuthoredLayout(b, `${p}/ThemeIcon`, { pos: [0, 20], rect_size: [32, 32] });
    b.patchComponent(p, T, { BestFit: true, MinSize: 20, MaxSize: 22, FontSize: 22,
      Padding: { left: 4, right: 4, top: 40, bottom: 4 }, Overflow: 1, SizeFit: false });
  }
  for (const name of ["Current", "After", "Shop", "Cancel", "Save"]) {
    const t = b.getComponent(`${A}/${name}`, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(b, `${A}/${name}`, { rect_size: [t.RectSize.x, 88] });
  }
  patchAuthoredLayout(b, `${A}/RemoveLongcoat`, { pos: [-382, -252], rect_size: [268, 88] });
  patchAuthoredLayout(b, `${A}/Reset`, { pos: [-100, -252], rect_size: [264, 88] });
  for (const name of ["RemoveLongcoat", "Reset"]) {
    b.patchComponent(`${A}/${name}`, T, { BestFit: true, MinSize: 20, MaxSize: 26, Overflow: 1, SizeFit: false });
  }
  patchAuthoredLayout(b, `${A}/PreviousPage`, { pos: [230, -302], rect_size: [88, 88] });
  patchAuthoredLayout(b, `${A}/NextPage`, { pos: [760, -302], rect_size: [88, 88] });
  patchAuthoredLayout(b, `${A}/PageLabel`, { pos: [495, -302], rect_size: [408, 56] });
  patchAuthoredLayout(b, `${A}/Help`, { pos: [495, -382] });
  return b;
}
module.exports = { applyAppearanceTouchLayout, A, CONTROLS };
if (require.main === module) applyAppearanceTouchLayout(UIBuilder.read("ui/CharacterDetailUI.ui")).write("ui/CharacterDetailUI.ui");
