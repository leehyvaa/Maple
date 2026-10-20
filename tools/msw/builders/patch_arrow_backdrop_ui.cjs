"use strict";
// Arrow-dodge arena backdrop candidates (2026-10-20).
// - ArrowPanel/Arena/Backdrop: a 382x382 sprite over the authored clearing and grass (last Arena child, so it
//   draws on top of them). It starts disabled;ManualExplorationArrowPresenterLogic.ApplyBackdrop
//   fills it from UI.ARROW_BACKDROP.* in PresentationAssetData, and index 0 keeps the authored forest.
// - TestControls/ArrowBackdrop: Maker practice-run button that cycles the candidates. It copies Retry's look and
//   shares MiningVariant's slot (only one of the two is shown, by minigame kind). The label is dynamic
//   (ui.minigame.test.arrow_bg_*), so no STATIC binding row.
// Idempotent: rerunning rewrites the same entities.
// Usage: node tools/msw/builders/patch_arrow_backdrop_ui.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
const ARENA = "ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Arena";
const CONTROLS = "ScreenRoot/TestControls";
// Authored placeholder only (UI.ARROW_BACKDROP.GRASS); runtime always rewrites it from the asset catalog.
const GRASS_RUID = "0e7a7c3748724d1193feb239a5b76c2e";

function apply(b) {
  b.sprite(`${ARENA}/Backdrop`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [382, 382],
    image_ruid: GRASS_RUID, color: "#FFFFFF", sprite_type: 0, raycast: false, enable: false });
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
if (require.main === module) apply(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: false });
