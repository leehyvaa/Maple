"use strict";
// Appearance tab-style toggles (Part0~9, CategoryGroups/Group1~3, Current, After) show selection by swapping the
// BLUE_SOFT_TAB part at runtime, so they author no tint transition. Under ColorTint the screen transition's
// interaction lock disabled them before the first render and MaintenanceAppearanceLayoutLogic's later switch to
// None froze the grey disabled tint (yellow tabs rendered khaki, blue tabs dull) — 2026-10-03.
// Usage: node tools/msw/builders/patch_appearance_tab_transitions.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const A = "ScreenRoot/Window/AppearanceLayout";
const TOGGLES = [...Array.from({ length: 10 }, (_, i) => `Part${i}`),
  ...Array.from({ length: 3 }, (_, i) => `CategoryGroups/Group${i + 1}`),
  ...Array.from({ length: 3 }, (_, i) => `Presets/Slot${i + 1}`), "Current", "After"];
function applyAppearanceTabTransitions(b) {
  for (const name of TOGGLES) b.patchComponent(`${A}/${name}`, "MOD.Core.ButtonComponent", { Transition: 0 });
  return b;
}
module.exports = { applyAppearanceTabTransitions, TOGGLES };
if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "CharacterDetailUI" + ".ui");
  applyAppearanceTabTransitions(UIBuilder.read(file)).write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/CharacterDetailUI", toggles: TOGGLES.length, transition: 0 }));
}
