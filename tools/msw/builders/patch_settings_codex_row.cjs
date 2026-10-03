"use strict";
// Settings → rule codex entry (2026-10-03). The rule codex is now entered from the settings window
// instead of per-screen help buttons. A "규칙 도감" row (ThemeCodexRow) styled like the reduced-motion row
// sits between the language row and the audio panel, with a primary "도감 열기" button
// (RuleCodexButton) in the same right-hand column as the other settings buttons. RuleCodexUILogic wires
// the button and returns to settings when the codex closes.
// To make room, the one-line body help ("소리와 화면 움직임을…") is switched off and the language row
// moves up into its place. Idempotent.
// Usage: node tools/msw/builders/patch_settings_codex_row.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { hitAreaSize } = require("./patch_touch_hit_area.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const C = "SettingsRoot/Window/Content";
const S = "MOD.Core.SpriteGUIRendererComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 };
const LANGUAGE_Y = 232;
const CODEX_Y = 140;

function cloneComponent(b, from, to, type, overrides = {}) {
  const source = structuredClone(b.getComponent(from, type));
  b.upsertComponent(to, type, { ...source, ...overrides });
}

function applySettingsCodexRow(b) {
  b.patch(`${C}/Body`, { enable: false });
  for (const name of ["ThemeLanguageRow", "LanguageLabel", "LanguageDropdown"]) {
    const t = b.getComponent(`${C}/${name}`, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(b, `${C}/${name}`, { pos: [t.anchoredPosition.x, LANGUAGE_Y] });
  }

  const row = `${C}/ThemeCodexRow`;
  if (!b.find(row)) b.empty(row, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, CODEX_Y], rect_size: [1250, 76] });
  patchAuthoredLayout(b, row, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, CODEX_Y], rect_size: [1250, 76] });
  cloneComponent(b, `${C}/ThemeMotionRow`, row, S);
  if (!b.find(`${row}/Icon`)) b.empty(`${row}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-570, 0], rect_size: [48, 48] });
  patchAuthoredLayout(b, `${row}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-570, 0], rect_size: [48, 48] });
  cloneComponent(b, `${C}/ThemeMotionRow/Icon`, `${row}/Icon`, S, { ImageRUID: { DataId: r["icon-mission"] } });

  const label = `${C}/CodexLabel`;
  if (!b.find(label)) b.empty(label, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-330, CODEX_Y], rect_size: [400, 56] });
  patchAuthoredLayout(b, label, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-330, CODEX_Y], rect_size: [400, 56] });
  cloneComponent(b, `${C}/MotionLabel`, label, T, { Text: "ui.settings.021", IsLocalizationKey: true, AllowAutomaticTranslation: true });
  cloneComponent(b, `${C}/MotionLabel`, label, S);

  const hint = `${C}/CodexHint`;
  if (!b.find(hint)) b.empty(hint, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [110, CODEX_Y], rect_size: [460, 56] });
  patchAuthoredLayout(b, hint, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [110, CODEX_Y], rect_size: [460, 56] });
  cloneComponent(b, `${C}/LanguageDropdown/Btn`, hint, T, {
    Text: "ui.settings.022", IsLocalizationKey: true, AllowAutomaticTranslation: true,
    HorizontalAlignment: 2, BestFit: true, MinSize: 18, MaxSize: 21, FontSize: 21, Overflow: 2,
  });
  cloneComponent(b, `${C}/MotionLabel`, hint, S);

  const button = `${C}/RuleCodexButton`;
  if (!b.find(button)) b.button(button, "", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [465, CODEX_Y], rect_size: [240, 64] });
  patchAuthoredLayout(b, button, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [465, CODEX_Y], rect_size: [240, 64] });
  cloneComponent(b, `${C}/ReducedMotionButton`, button, S, { ImageRUID: { DataId: r["button-primary-safe"] }, Type: 1, Color: white, RaycastTarget: true });
  cloneComponent(b, `${C}/ReducedMotionButton`, button, "MOD.Core.ButtonComponent");
  cloneComponent(b, `${C}/ReducedMotionButton`, button, T, { Text: "ui.settings.023", IsLocalizationKey: true, AllowAutomaticTranslation: true, FontColor: white });
  const [w, h] = hitAreaSize(b, `/ui/HeadquartersUI/${button}`);
  const area = `${button}/TouchArea`;
  if (!b.find(area)) b.sprite(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h], alpha: 0, raycast: true });
  else b.patch(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h] });
  return b;
}

module.exports = { applySettingsCodexRow };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applySettingsCodexRow(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", settingsCodexRow: true }));
}
