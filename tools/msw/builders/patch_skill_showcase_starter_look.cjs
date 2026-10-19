"use strict";
// 2026-10-16: the skill showcase can dress its caster in the fixed starter looks (StarterAppearanceData).
// Adds ScreenRoot/Appearance as an exact skin copy of ResetPlacement, placed in the free title row left of Close.
const R = "ScreenRoot/";

function applyStarterLookButton(b) {
  if (!b.find(R + "Appearance")) {
    b.button(R + "Appearance", "외형: 기본", { pos: [240, 480], rect_size: [360, 88] });
    const source = b.find(R + "ResetPlacement").jsonString["@components"] || [];
    for (const component of source) {
      const type = component["@type"];
      if (type === "MOD.Core.UITransformComponent") continue;
      b.upsertComponent(R + "Appearance", type, JSON.parse(JSON.stringify(component)));
    }
  }
  b.patch(R + "Appearance", { pos: [240, 480], rect_size: [360, 88] });
  b.patchComponent(R + "Appearance", "MOD.Core.TextGUIRendererComponent",
    { Text: "외형: 기본", FontSize: 26, BestFit: true, MinSize: 18, MaxSize: 26 });
  return b;
}

module.exports = { applyStarterLookButton };

if (require.main === module) {
  const { UIBuilder } = require("./lib/project_ui_builder.cjs");
  const b = UIBuilder.read("ui/SkillShowcaseUI.ui");
  applyStarterLookButton(b).write("ui/SkillShowcaseUI.ui", { lint: true, strict: true });
}
