"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const A = "ScreenRoot/Window/AppearanceLayout";
const T = "MOD.Core.TextGUIRendererComponent";
const CONTROLS = [...Array.from({ length: 10 }, (_, i) => `Part${i}`),
  ...Array.from({ length: 3 }, (_, i) => `CategoryGroups/Group${i + 1}`),
  "Current", "After", "RemoveLongcoat", "Reset", "PreviousPage", "NextPage", "Shop", "Cancel", "Save"];
function applyAppearanceTouchLayout(b) {
  // Reuse two columns across basic appearance, clothing and accessory groups.
  for (let i = 0; i < 10; i++) {
    const p = `${A}/Part${i}`;
    patchAuthoredLayout(b, p, { pos: [-799 + (i % 2) * 128, 184 - Math.floor(i / 2) * 104], rect_size: [112, 88] });
    patchAuthoredLayout(b, `${p}/ThemeIcon`, { pos: [0, 20], rect_size: [32, 32] });
    b.patch(`${p}/ThemeIcon`, { enable: false });
    b.patchComponent(p, T, { BestFit: true, MinSize: 20, MaxSize: 22, FontSize: 22,
      Padding: { left: 4, right: 4, top: 4, bottom: 4 }, Overflow: 1, SizeFit: false });
  }
  const style = b.getComponent(`${A}/Part0`, "MOD.Core.SpriteGUIRendererComponent");
  if (b.find(`${A}/CategoryGroups`)) patchAuthoredLayout(b, `${A}/CategoryGroups`, { pos: [-735, 308], rect_size: [272, 88] });
  else b.empty(`${A}/CategoryGroups`, { pos: [-735, 308], rect_size: [272, 88] });
  for (let i = 1; i <= 3; i++) {
    const p = `${A}/CategoryGroups/Group${i}`;
    if (b.find(p)) patchAuthoredLayout(b, p, { pos: [(i - 2) * 92, 0], rect_size: [88, 88] });
    else b.button(p, ["기본", "의상", "장식"][i - 1], { pos: [(i - 2) * 92, 0], rect_size: [88, 88],
      image_ruid: style.ImageRUID.DataId, bg_color: "#FFFFFF", color: "#29374E", font_size: 24, sprite_type: 0 });
    b.patchComponent(p, T, { Font: "Maple", BestFit: true, MinSize: 20, MaxSize: 24, Overflow: 1, SizeFit: false });
  }
  for (let i = 1; i <= 12; i++) {
    const card = `${A}/Cards/Card${i}`;
    if (b.find(`${card}/ColorSwatch`)) b.patch(`${card}/ColorSwatch`, { enable: false });
    else b.sprite(`${card}/ColorSwatch`, { pos: [80, 28], rect_size: [24, 24], color: "#FFFFFF", enable: false, raycast: false });
    // Avatar thumbnails draw about 1.45x the box height (AspectOnly keeps the item's own padding),
    // so the box stays small enough that hair and caps end inside the card and above the label.
    patchAuthoredLayout(b, `${card}/Icon`, { pos: [0, 14], rect_size: [84, 54] });
    patchAuthoredLayout(b, `${card}/Label`, { pos: [0, -40], rect_size: [184, 34] });
    b.patchComponent(`${card}/Label`, T, { BestFit: true, MinSize: 20, MaxSize: 22, FontSize: 22, Overflow: 1, SizeFit: false });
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
  // Preset content and transition authoring have independent producers; a touch
  // layout pass must preserve their current assets, input components and bindings.
  return b;
}
module.exports = { applyAppearanceTouchLayout, A, CONTROLS };
if (require.main === module) applyAppearanceTouchLayout(UIBuilder.read("ui/CharacterDetailUI.ui")).write("ui/CharacterDetailUI.ui");
