"use strict";
// Magic engraving blue-sky parts (2026-10-03).
// - Equipment grid: the template still used the dungeon theme item slot (silver frame) and gold select ring, so
//   the hub engraving screen showed different cards from the warehouse. It now starts as the slot-empty tile
//   (Sliced, 120x150). MagicEngravingPresenterLogic swaps it to slot-selected for the chosen item, and the
//   select ring stays off. The "장착" badge label was navy on dark green and is now white.
// - Inheritance dialog: Cancel used the primary part like Confirm and now uses secondary, as the other
//   blue-sky confirm dialogs do. The full-screen backdrop is left to patch_modal_dim_films.cjs.
// Idempotent.
// Usage: node tools/msw/builders/patch_engraving_blue_sky_parts.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "MagicEngravingUI" + ".ui");
const T = "ScreenRoot/Window/EquipmentPanel/EquipmentGrid/ItemTemplate";
const INHERIT = "ScreenRoot/InheritanceDialog/Window";
const S = "MOD.Core.SpriteGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 };

function applyEngravingBlueSkyParts(b) {
  b.patchComponent(T, S, { ImageRUID: { DataId: r["slot-empty"] }, Type: 1, Color: white });
  b.patch(`${T}/HighlightBorder`, { enable: false });
  b.patchComponent(`${T}/EquippedBadge/Label`, "MOD.Core.TextGUIRendererComponent", { FontColor: white });
  b.patchComponent(`${INHERIT}/Cancel`, S, { ImageRUID: { DataId: r["button-secondary-safe"] }, Color: white });
  return b;
}

module.exports = { applyEngravingBlueSkyParts };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyEngravingBlueSkyParts(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/MagicEngravingUI", engravingParts: true }));
}
