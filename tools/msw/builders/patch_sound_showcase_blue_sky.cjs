"use strict";
// Maker sound audition screen on the blue-sky volume parts (2026-10-03). build_sound_showcase.cjs authored a
// dark navy flat screen (tinted default sprites, #0B1729 backdrop) and its volume slider rendered as a white
// block. This mirrors SkillShowcaseUI: panel-content backdrop/detail panel, safe 9-slice secondary buttons
// with white labels, navy body text, and the settings-screen solid slider strip. SoundShowcaseUILogic swaps the
// selected tab/filter/row to the accent part at runtime instead of tinting.
// Run after build_sound_showcase.cjs (which also edits HeadquartersUI, so it is not rerun here). Idempotent.
// Usage: node tools/msw/builders/patch_sound_showcase_blue_sky.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");

const root = path.resolve(__dirname, "../../..");
const assets = require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"));
const r = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const { SOLID_RUID } = require("./lib/ui_solid_strip_policy.cjs");
const white = { r: 1, g: 1, b: 1, a: 1 }, ink = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const track = { r: 52 / 255, g: 65 / 255, b: 80 / 255, a: 1 }, mint = { r: 87 / 255, g: 196 / 255, b: 175 / 255, a: 1 };
const R = "ScreenRoot/";

function applySoundShowcaseBlueSky(b) {
  const skin = (p, id, type) => b.patchComponent(R + p, S, { ImageRUID: { DataId: r[id] }, Type: type, Color: white });
  skin("Backdrop", "panel-content", 1);
  skin("DetailPanel", "panel-content", 1);
  const buttons = ["Close", "TabCOMMON", "TabSKILL", "TabMONSTER", "TabBGM", "DetailPanel/Play", "DetailPanel/Stop",
    "Previous", "Repeat", "Next", "List/Template"];
  for (let i = 1; i <= 7; i++) buttons.push("Sub" + i);
  for (const p of buttons) {
    skin(p, "button-secondary-safe", 1);
    b.patchComponent(R + p, T, { FontColor: white });
  }
  for (const p of ["Title", "Subtitle", "Count", "Footnote", "DetailPanel/Name", "DetailPanel/Details",
    "DetailPanel/Playback", "DetailPanel/VolumeLabel"]) b.patchComponent(R + p, T, { FontColor: ink });
  skin("Search", "panel-content", 1);
  b.patchComponent(R + "Search", T, { FontColor: ink });
  b.patchComponent(R + "Search", "MOD.Core.TextGUIRendererInputComponent", { PlaceHolderColor: { r: 0.45, g: 0.55, b: 0.68, a: 1 } });
  // Same solid track/mint strip as the settings volume sliders (lib/ui_progress_policy.cjs gauge policy).
  layout(b, R + "DetailPanel/Volume", { rect_size: [268, 36] });
  b.patchComponent(R + "DetailPanel/Volume", S, { ImageRUID: { DataId: SOLID_RUID }, Type: 1, Color: track });
  b.patchComponent(R + "DetailPanel/Volume", "MOD.Core.SliderComponent", {
    FillRectColor: mint, FillRectImageRUID: { DataId: SOLID_RUID }, HandleColor: white,
    HandleImageRUID: { DataId: r["button-square"] }, HandleSize: { x: 42, y: 54 },
    FillRectPadding: { left: 4, right: 4, top: 9, bottom: 9 },
  });
  return b;
}

module.exports = { applySoundShowcaseBlueSky };

if (require.main === module) {
  const file = path.join(root, "ui", "SoundShowcaseUI" + ".ui");
  const b = UIBuilder.read(file);
  applySoundShowcaseBlueSky(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/SoundShowcaseUI", blueSky: true }));
}
