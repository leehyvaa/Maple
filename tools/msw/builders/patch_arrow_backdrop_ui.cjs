"use strict";
// Arrow-dodge arena backdrop candidates (2026-10-20).
// - ArrowPanel/Arena/Backdrop: a 382x382 rect mask over the authored clearing and grass (last Arena child, so it
//   draws on top of them). Its child Image holds a scene sprite; ManualExplorationArrowPresenterLogic.ApplyBackdrop
//   sizes Image to cover the mask at the sprite's own aspect (no stretching) and fills it from UI.ARROW_BACKDROP.*
//   in PresentationAssetData. Backdrop starts disabled; index 0 keeps the authored forest.
// - TestControls/ArrowBackdrop: Maker practice-run button that cycles the candidates. It copies Retry's look and
//   shares MiningVariant's slot (only one of the two is shown, by minigame kind). The label is dynamic
//   (ui.minigame.test.arrow_bg_*), so no STATIC binding row.
// Idempotent: rerunning rewrites the same entities (the first version's plain Backdrop sprite is replaced).
// Usage: node tools/msw/builders/patch_arrow_backdrop_ui.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
const ARENA = "ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Arena";
const CONTROLS = "ScreenRoot/TestControls";
// Authored placeholder only (UI.ARROW_BACKDROP.RUINED_FORTRESS, 724x628 covered to 440x382); runtime rewrites it.
const PLACEHOLDER_RUID = "25239d491c8d4adb9f72730b1e59ab36";

function apply(b) {
  const backdrop = `${ARENA}/Backdrop`;
  const existing = b.find(backdrop);
  if (existing && !b.getComponent(backdrop, "MOD.Core.MaskComponent")) b.remove(backdrop);
  b.mask(backdrop, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [382, 382], image_ruid: "",
    enable: false });
  b.sprite(`${backdrop}/Image`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [440, 382],
    image_ruid: PLACEHOLDER_RUID, color: "#FFFFFF", sprite_type: 0, raycast: false });
  const target = `${CONTROLS}/ArrowBackdrop`;
  b.button(target, "", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [727, 361], rect_size: [310, 88], font_size: 28,
    enable: false });
  for (const type of ["MOD.Core.SpriteGUIRendererComponent", "MOD.Core.ButtonComponent", "MOD.Core.TextGUIRendererComponent"]) {
    const source = { ...b.getComponent(`${CONTROLS}/Retry`, type) };
    if (type === "MOD.Core.TextGUIRendererComponent") Object.assign(source, { Text: "", IsLocalizationKey: false });
    b.upsertComponent(target, type, source);
  }
  return b;
}

module.exports = { apply };
// strict=false: the file carries one pre-existing lint error (ActivityRoot/Title off-canvas) unrelated to this patch.
if (require.main === module) apply(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: false });
