"use strict";
// Help film (2026-10-05). The help overlay and the first-entry tutorial share one look: a dark film with
// every explained feature cut out bright at once, and each feature's title + body written straight onto
// the film next to it with an arrow — no popup cards, no paging. HelpOverlayLogic.LayoutCallouts fills it:
//   OverlayRoot/Dim            transparent tap catcher (closes the film)
//   OverlayRoot/Shade/TileN    black film pieces tiled around the highlighted holes (pool of 48)
//   OverlayRoot/CalloutN       gold frame (Top/Bottom/Left/Right) + soft glow ring (Glow*) around a hole,
//                              Label (no background) with Title/Body, Arrow (Stem + Head) from text to hole
//   OverlayRoot/CloseHint      "tap anywhere to close"
//   OverlayRoot/Catch*         four clear tap catchers framing an action film's hole (2026-10-09): the action
//                              feature under the hole stays pressable while a tap anywhere else still closes
// Text carries a soft black underlay and a thin outline so it reads on any screen beneath the film.
// Idempotent; runs after build_onboarding_ui.cjs buildHelpOverlay. Usage: node tools/msw/builders/patch_help_overlay_film.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
// Borderless opaque square: the default panel sprite has rounded corners that turn stretched film tiles into blobs.
const { SOLID_RUID } = require("./lib/ui_solid_strip_policy.cjs");

const FILE = path.join(root, "ui", "HelpOverlayUI" + ".ui");
const S = "MOD.Core.SpriteGUIRendererComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const U = "MOD.Core.UITransformComponent";
const SLOTS = 8;
const TILES = 48;
const GOLD = { r: 1, g: 0.84, b: 0.42, a: 1 };
const GLOW = { r: 1, g: 0.84, b: 0.42, a: 0.26 };
const INK = { r: 0.97, g: 0.95, b: 0.9, a: 1 };
// 0.88 (2026-10-06): at 0.8 the screen under a label still showed through enough to clutter the copy.
const SHADE = { r: 0.02, g: 0.03, b: 0.06, a: 0.88 };
const CLEAR = { r: 0.02, g: 0.03, b: 0.06, a: 0 };
const OUTLINE = { r: 0.04, g: 0.05, b: 0.08, a: 1 };
const UNDERLAY = { r: 0, g: 0, b: 0, a: 0.85 };

function readable(extra) {
  // Shared text look on the film: Maple font, soft drop shadow and thin outline, runtime-filled copy.
  return { Font: "Maple", FontColor: INK, OutlineColor: OUTLINE, OutlineWidth: 0.12, Underlay: true, UnderlayColor: UNDERLAY,
    UnderlayDilate: 0.35, UnderlaySoftness: 0.55, UnderlayOffsetX: 0, UnderlayOffsetY: -0.6, BestFit: false, Overflow: 0,
    AllowAutomaticTranslation: false, IsRichText: false, IsLocalizationKey: false, ...extra };
}

function textNode(b, name, extra) {
  if (!b.find(name)) b.text(name, "", { rect_size: [400, 40] });
  b.patch(name, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [400, 40], localize: false });
  b.patchComponent(name, S, { RaycastTarget: false });
  b.patchComponent(name, T, readable(extra));
}

function solid(b, name, color) {
  b.patchComponent(name, S, { ImageRUID: { DataId: SOLID_RUID }, Color: color, RaycastTarget: false, Type: 0, PreserveSprite: 0,
    Outline: false, DropShadow: false });
}

function bar(b, name, color) {
  if (!b.find(name)) b.sprite(name, { rect_size: [10, 10], color: "#FFFFFF", sprite_type: 0 });
  solid(b, name, color);
}

function applyHelpOverlayFilm(b) {
  // The film is now drawn by Shade tiles around the holes; Dim only catches the closing tap.
  b.patchComponent("OverlayRoot/Dim", S, { Color: CLEAR, RaycastTarget: true });
  if (!b.find("OverlayRoot/Shade")) b.empty("OverlayRoot/Shade", { rect_size: [10, 10] });
  b.patch("OverlayRoot/Shade", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [10, 10] });
  for (let index = 1; index <= TILES; index += 1) {
    const tile = `OverlayRoot/Shade/Tile${index}`;
    if (!b.find(tile)) b.sprite(tile, { rect_size: [10, 10], color: "#FFFFFF", sprite_type: 0, enable: false });
    solid(b, tile, SHADE);
    b.patch(tile, { enable: false });
  }
  for (let index = 1; index <= SLOTS; index += 1) {
    const slot = `OverlayRoot/Callout${index}`;
    if (!b.find(slot)) b.empty(slot, { rect_size: [10, 10], enable: false });
    b.patch(slot, { enable: false });
    for (const edge of ["Top", "Bottom", "Left", "Right"]) {
      bar(b, `${slot}/Glow${edge}`, GLOW);
      bar(b, `${slot}/${edge}`, GOLD);
    }
    const label = `${slot}/Label`;
    if (!b.find(label)) b.panel(label, { rect_size: [400, 140] });
    b.patch(label, { anchor: "middle-center", pivot: [0.5, 0.5], rect_size: [400, 140] });
    // No card behind the copy: the label is only a layout box.
    b.patchComponent(label, S, { Color: CLEAR, RaycastTarget: false });
    textNode(b, `${label}/Title`, { FontSize: 28, FontStyle: 1, FontColor: GOLD, HorizontalAlignment: 2, VerticalAlignment: 512 });
    textNode(b, `${label}/Body`, { FontSize: 21, FontStyle: 0, HorizontalAlignment: 2, VerticalAlignment: 256, LineSpacing: 6 });
    for (const retired of ["Page", "Next"]) if (b.find(`${label}/${retired}`)) b.patch(`${label}/${retired}`, { enable: false });
    const arrow = `${slot}/Arrow`;
    if (!b.find(arrow)) b.empty(arrow, { rect_size: [100, 24] });
    b.patch(arrow, { anchor: "middle-center", pivot: [0.5, 0.5], rect_size: [100, 24] });
    bar(b, `${arrow}/Stem`, GOLD);
    b.patch(`${arrow}/Stem`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-9, 0], rect_size: [82, 4] });
    // Head points along +x; HelpOverlayLogic rotates the whole Arrow toward the hole.
    if (!b.find(`${arrow}/Head`)) b.polygon(`${arrow}/Head`, { rect_size: [18, 22], points: [[-9, -11], [9, 0], [-9, 11]], color: "#FFD66B" });
    b.patch(`${arrow}/Head`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [41, 0], rect_size: [18, 22] });
  }
  textNode(b, "OverlayRoot/CloseHint", { FontSize: 22, FontStyle: 0, FontColor: { r: 0.85, g: 0.87, b: 0.92, a: 1 },
    HorizontalAlignment: 2, VerticalAlignment: 512 });
  b.patch("OverlayRoot/CloseHint", { anchor: "bottom-center", pivot: [0.5, 0.5], pos: [0, 34], rect_size: [900, 40] });
  // Action films disable Dim and frame the pressable feature with these; HelpOverlayLogic.PlaceCatchers sizes them.
  for (const side of ["CatchTop", "CatchBottom", "CatchLeft", "CatchRight"]) {
    const catcher = `OverlayRoot/${side}`;
    if (!b.find(catcher)) b.button(catcher, "", { rect_size: [100, 100], bg_color: "#05080F", sprite_type: 1 });
    b.patch(catcher, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [100, 100], enable: false, localize: false });
    b.patchComponent(catcher, S, { ImageRUID: { DataId: SOLID_RUID }, Color: CLEAR, RaycastTarget: true, Type: 0 });
  }
  return b;
}

module.exports = { applyHelpOverlayFilm };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyHelpOverlayFilm(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HelpOverlayUI", helpOverlayFilm: true, slots: SLOTS, tiles: TILES }));
}
