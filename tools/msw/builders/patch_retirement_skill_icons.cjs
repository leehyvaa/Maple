"use strict";
// Retirement inheritance picker (SkillChoiceUI RETIREMENT mode, 2026-10-03): each candidate row shows only the
// skill icon and name. The icon is its own button so hovering it opens the skill tooltip (source, grade, why it
// is not inheritable, full effect); clicking it selects the row like the row itself. The tooltip copies the
// maintenance SkillTooltip layout so _MonsterInfoTooltipPresenterLogic:Layout and the maintenance pointer
// placement can be reused unchanged.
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

// Pointer tooltip, same geometry/colours as ExpeditionMaintenanceUI/ScreenRoot/SkillTooltip.
const ink = { r: 0.1254902, g: 0.168627456, b: 0.23137255, a: 1 };
const sub = { r: 0.219607845, g: 0.2784314, b: 0.3647059, a: 1 };
b.sprite(T, { rect_size: [420, 220], pos: [0, 0], image_ruid: "1dacf99414f84b9fbb3251f79bed218b", sprite_type: 1,
  color: { r: 0.97, g: 0.95, b: 0.9, a: 1 }, raycast: false, enable: false });
b.patch(T, { pivot: [0, 1], enable: false });
b.upsertComponent(T, "MOD.Core.CanvasGroupComponent", { Enable: true, GroupAlpha: 1, Interactable: false, BlocksRaycasts: false });
const corner = (p, pos, size) => b.patch(p, { anchor: "top-left", pivot: [0, 1], pos, rect_size: size });
b.sprite(`${T}/IconFrame`, { image_ruid: "c26a3cc43a2347979a54ad4d35292271", sprite_type: 1,
  color: { r: 0.6666667, g: 0.654902, b: 0.58431375, a: 1 }, raycast: false });
corner(`${T}/IconFrame`, [14, -14], [72, 72]);
b.sprite(`${T}/IconFrame/Inset`, { image_ruid: "c26a3cc43a2347979a54ad4d35292271", sprite_type: 1,
  color: { r: 0.141176477, g: 0.152941182, b: 0.1882353, a: 1 }, raycast: false, rect_size: [68, 68], pos: [0, 0] });
b.sprite(`${T}/Icon`, { sprite_type: 0, color: "#FFFFFF", raycast: false });
corner(`${T}/Icon`, [18, -18], [64, 64]);
const line = (name, size, color, bold, alignment, pos, rect) => {
  const p = `${T}/${name}`;
  b.text(p, "", { size, color, bold, alignment });
  corner(p, pos, rect);
  b.patch(p, { localize: false });
  b.patchComponent(p, TX, { Font: "Maple", AllowAutomaticTranslation: false, IsRichText: false });
};
line("Title", 28, { r: 0.1254902, g: 0.2, b: 0.309803933, a: 1 }, true, 3, [100, -12], [306, 38]);
line("Grade", 22, sub, false, 3, [100, -50], [306, 27]);
line("Level", 22, sub, false, 3, [100, -77], [306, 27]);
b.sprite(`${T}/Divider`, { image_ruid: "6a379e281f664c8992b6cac142b2e798", sprite_type: 0,
  color: { r: 0.41568628, g: 0.435294122, b: 0.4862745, a: 1 }, raycast: false });
corner(`${T}/Divider`, [16, -112], [388, 1]);
line("Description", 26, ink, false, 0, [16, -124], [388, 80]);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillChoiceUI", icons: 10, tooltip: T }));
