"use strict";
// Stepped help card (2026-10-03). The help overlay now walks a screen's features one step at a time
// (HelpOverlayLogic.Advance), so only Callout1 is used and its card can be larger: a light blue-sky window
// part with navy text, a "n / total" page count at the bottom left and a "다음"/"닫기" cue chip at the bottom
// right. Neither the card nor the chip takes raycasts, so a tap anywhere reaches the film and advances.
// Called at the end of build_onboarding_ui.cjs buildHelpOverlay; also runnable on its own. Idempotent.
// Usage: node tools/msw/builders/patch_help_overlay_steps.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "HelpOverlayUI" + ".ui");
const S = "MOD.Core.SpriteGUIRendererComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 };
const NAVY = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const SLATE = { r: 0.22, g: 0.29, b: 0.42, a: 1 };
const MUTED = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const CARD = "OverlayRoot/Callout1/Label";
const CARD_SIZE = [640, 240];

function runtimeText(b, name, text, options) {
  // Runtime-filled copy: never a locale key in the file, never auto-translated.
  if (!b.find(name)) b.text(name, "", options);
  b.patch(name, { anchor: options.anchor || "middle-center", pivot: options.pivot || [0.5, 0.5], pos: options.pos, rect_size: options.rect_size, localize: false });
  b.patchComponent(name, T, { AllowAutomaticTranslation: false, IsRichText: false, IsLocalizationKey: false, ...text });
}

function applyHelpOverlaySteps(b) {
  b.patch(CARD, { rect_size: CARD_SIZE });
  b.patchComponent(CARD, S, { ImageRUID: { DataId: r["panel-window"] }, Type: 1, Color: white, RaycastTarget: false });
  runtimeText(b, `${CARD}/Title`, { FontSize: 30, MaxSize: 30, MinSize: 22, BestFit: true, Overflow: 2, FontStyle: 1, Font: "Maple", FontColor: NAVY,
    HorizontalAlignment: 1, VerticalAlignment: 512 }, { pos: [0, 78], rect_size: [584, 44] });
  runtimeText(b, `${CARD}/Body`, { FontSize: 24, MaxSize: 24, MinSize: 18, BestFit: true, Overflow: 2, FontStyle: 0, Font: "Maple", FontColor: SLATE,
    HorizontalAlignment: 1, VerticalAlignment: 256 }, { pos: [0, -4], rect_size: [584, 108] });
  runtimeText(b, `${CARD}/Page`, { FontSize: 24, MaxSize: 24, MinSize: 18, BestFit: false, Overflow: 1, FontStyle: 1, Font: "Maple", FontColor: MUTED,
    HorizontalAlignment: 1, VerticalAlignment: 512 }, { anchor: "bottom-left", pivot: [0, 0], pos: [28, 18], rect_size: [180, 44] });
  const cue = `${CARD}/Next`;
  if (!b.find(cue)) b.sprite(cue, { anchor: "bottom-right", pivot: [1, 0], pos: [-20, 16], rect_size: [148, 52], image_ruid: r["button-accent-safe"], raycast: false });
  b.patch(cue, { anchor: "bottom-right", pivot: [1, 0], pos: [-20, 16], rect_size: [148, 52], localize: false });
  b.patchComponent(cue, S, { ImageRUID: { DataId: r["button-accent-safe"] }, Type: 1, Color: white, RaycastTarget: false });
  // Start from the title's full text component so every renderer field is authored, then restyle.
  if (!b.hasComponent(cue, T)) b.upsertComponent(cue, T, structuredClone(b.getComponent(`${CARD}/Title`, T)));
  // The bottom hint now reads "tap for the next tip" on every step but the last.
  b.patch("OverlayRoot/CloseHint", { anchor: "bottom-center", pivot: [0.5, 0.5], pos: [0, 28], rect_size: [900, 40] });
  b.patchComponent("OverlayRoot/CloseHint", T, { FontSize: 24, MaxSize: 24, MinSize: 18, BestFit: true, Overflow: 1 });
  b.patchComponent(cue, T, { Text: "", FontSize: 24, MaxSize: 24, MinSize: 18, BestFit: true, Overflow: 1, FontStyle: 1, Font: "Maple", FontColor: NAVY,
    HorizontalAlignment: 2, VerticalAlignment: 512, AllowAutomaticTranslation: false, IsRichText: false, IsLocalizationKey: false });
  return b;
}

module.exports = { applyHelpOverlaySteps };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyHelpOverlaySteps(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HelpOverlayUI", helpOverlaySteps: true }));
}
