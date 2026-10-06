"use strict";
// Exploration bag sort button (2026-10-05). A header capsule at the bag's top-right sends BAG_SORT once:
// the server reorders by item grade (rarest first, skill stones ahead of other kinds at the same grade).
// Drag-swap stays, so the player can still hand-pick the emergency-escape top 10 after sorting.
// The button wears the trash's secondary look (dungeon skin BTN_SECONDARY / TEXT_ON_SECONDARY, bound in
// generate_dungeon_ui_skin.cjs) with a cream three-bar "descending" glyph like the trash's vector bin.
// The title narrows to 220 (BestFit) so the longest locale stays clear of the button.
// Idempotent. Usage: node tools/msw/builders/patch_manual_bag_sort_button.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const BAG = "ScreenRoot/Window/InventoryRoot";
const BUTTON = `${BAG}/SortButton`;
const T = "MOD.Core.TextGUIRendererComponent";

function upsert(b, p, create, transform) {
  if (!b.find(p)) create();
  b.patch(p, transform);
}

function applyManualBagSortButton(b) {
  upsert(b, BUTTON, () => b.button(BUTTON, "", {}), { anchor: "top-right", pivot: [1, 1], pos: [-14, -20], rect_size: [96, 48] });
  // Same whole-image capsule and tint as the trash until the dungeon skin swaps in BTN_SECONDARY.
  b.patchComponent(BUTTON, "MOD.Core.SpriteGUIRendererComponent", { ImageRUID: { DataId: "2860136c06ab075439721c027de365af" },
    Type: 0, Color: { r: 0.4, g: 0.305882365, b: 0.258823544, a: 1 }, RaycastTarget: true });
  b.patchComponent(BUTTON, T, { Text: "" });
  // Bars shrink downward: "highest first".
  [[0, 22, 10], [1, 16, 2], [2, 10, -6]].forEach(([i, width, y]) => {
    const bar = `${BUTTON}/Bar${i + 1}`;
    const half = width / 2;
    upsert(b, bar, () => b.polygon(bar, { points: [[-half, -2], [half, -2], [half, 2], [-half, 2]], color: "#F5E6C8" }),
      { anchor: "middle-center", pos: [-28 - (22 - width) / 2, y], rect_size: [width, 4] });
  });
  const label = `${BUTTON}/Label`;
  upsert(b, label, () => b.text(label, "ui.manual.inventory.sort", { size: 22, color: "#FFF4DE", alignment: 4 }),
    { anchor: "middle-center", pos: [12, 0], rect_size: [58, 40] });
  b.patchComponent(label, T, { Text: "ui.manual.inventory.sort", IsLocalizationKey: true, AllowAutomaticTranslation: true,
    FontSize: 22, BestFit: true, MinSize: 14, MaxSize: 22, HorizontalAlignment: 2, VerticalAlignment: 512 });
  b.patch(`${BAG}/Title`, { rect_size: [220, 44] });
  b.patchComponent(`${BAG}/Title`, T, { BestFit: true, MinSize: 20, MaxSize: 30 });
  return b;
}

// The bag grid's scrollbar kept the retired light-wood colors (brown 8px handle on a beige track), which
// vanish on the dark dungeon-skin panel. It stays AutoHide (only while the bag overflows one page) but
// becomes a 10px cream handle on a faint dark track, like the journal's readable bar.
function applyManualBagScrollbar(b) {
  b.patchComponent(`${BAG}/Grid`, "MOD.Core.GridViewComponent", {
    ScrollBarVisible: 1, ScrollBarThickness: 10,
    ScrollBarHandleColor: { r: 0.91, g: 0.84, b: 0.68, a: 0.95 },
    ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0.28 },
  });
  return b;
}

module.exports = { applyManualBagSortButton, applyManualBagScrollbar };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
  const b = UIBuilder.read(file);
  applyManualBagSortButton(b);
  applyManualBagScrollbar(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ManualExplorationUI", bagSortButton: true }));
}
