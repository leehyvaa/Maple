"use strict";
// Maker practice-run toggle that flips the mining chrome between design candidates A and B
// (ManualExplorationMiningPresenterLogic.MiningUIVariant). It copies Retry's look and sits right below it.
// The label is dynamic: MiniGameTestUILogic writes ui.minigame.test.mining_ui_a/_b, so no STATIC binding row.
// Idempotent: rerunning rewrites the same entity.
// Usage: node tools/msw/builders/patch_mining_variant_toggle_ui.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
const BASE = "ScreenRoot/TestControls";

function apply(b) {
  const target = `${BASE}/MiningVariant`;
  b.button(target, "", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [727, 361], rect_size: [310, 88], font_size: 28 });
  for (const type of ["MOD.Core.SpriteGUIRendererComponent", "MOD.Core.ButtonComponent", "MOD.Core.TextGUIRendererComponent"]) {
    const source = { ...b.getComponent(`${BASE}/Retry`, type) };
    if (type === "MOD.Core.TextGUIRendererComponent") Object.assign(source, { Text: "", IsLocalizationKey: false });
    b.upsertComponent(target, type, source);
  }
  return b;
}

module.exports = { apply };
if (require.main === module) apply(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: true });
