"use strict";
// Retirement inheritance picker (SkillChoiceUI RETIREMENT mode, 2026-10-03): each candidate row shows only the
// skill icon and name. The icon is its own button so hovering it opens the skill tooltip (source, grade, why it
// is not inheritable, full effect); clicking it selects the row like the row itself. Its tooltip uses the
// shared dungeon-preview card authoring and MonsterInfoTooltipPresenterLogic presentation.
// Idempotent: re-running keeps entity UUIDs. HubThemeLogic only restyles catalogued entities, so the new
// children keep their authored look in both hub and dungeon contexts.
// Usage: node tools/msw/builders/patch_retirement_skill_icons.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "SkillChoiceUI" + ".ui");
const R = "ScreenRoot/Window/Retirement";
const T = "ScreenRoot/SkillTooltip";
const S = "MOD.Core.SpriteGUIRendererComponent";
const TX = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);

for (let index = 1; index <= 10; index++) {
  const row = `${R}/Candidate${index}`;
  // Leave room for the 64px icon (16px inset) so the centred name never runs under it.
  b.patchComponent(row, TX, { Padding: { left: 96, right: 16, top: 0, bottom: 0 } });
  const icon = `${row}/Icon`;
  b.button(icon, "", { anchor: "middle-left", pos: [48, 0], rect_size: [64, 64], bg_color: "#FFFFFF" });
  b.patch(icon, { localize: false });
  b.patchComponent(icon, S, { Type: 0, PreserveSprite: 1, RaycastTarget: true, Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patchComponent(icon, TX, { Enable: false });
}

// The same skill card as dungeon preview, maintenance and combat HUD.
require('./lib/monster_info_tooltip_layout.cjs').authorInfoTooltip(b,T);
b.upsertComponent(T, "MOD.Core.CanvasGroupComponent", { Enable: true, GroupAlpha: 1, Interactable: false, BlocksRaycasts: false });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillChoiceUI", icons: 10, tooltip: T }));
