"use strict";
// Bag keep-slot padlock tooltip (2026-10-18 feedback): the top-left bag cell (gold ring) carries a small gold
// padlock painted at runtime (ManualExplorationInventoryPresentationLogic.ApplyKeepSlotLock). Hovering (PC) or
// tapping (mobile) it shows this two-line card next to the padlock:
//   "던전에서 패퇴 시 지킬 수 있는 아이템 슬롯입니다. / 다만 다른 탐험대와의 전투에선 지킬 수 없습니다."
// The card lives on InventoryRoot (not inside the scrolling, masked Grid) and is positioned beside the padlock
// when it opens. Same dark sliced card as the closure-clock and low-food tooltips. Idempotent.
// Usage: node tools/msw/builders/patch_bag_keep_slot_tip.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui", "ManualExplorationUI" + "." + "ui");
const BAG = "ScreenRoot/Window/InventoryRoot";
const TIP = `${BAG}/KeepSlotTip`;
const T = "MOD.Core.TextGUIRendererComponent";
const TIP_PANEL = "2860136c06ab075439721c027de365af";
const TIP_SIZE = [420, 92];

function apply(b) {
  if (!b.find(BAG)) throw new Error("Missing " + BAG);
  b.sprite(TIP, { anchor: "middle-center", pivot: [0, 1], pos: [0, 0], rect_size: TIP_SIZE,
    image_ruid: TIP_PANEL, sprite_type: 1, color: { r: 0.11, g: 0.08, b: 0.06, a: 0.95 }, raycast: false,
    enable: false, display_order: 990 });
  b.text(`${TIP}/Label`, "", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [TIP_SIZE[0] - 24, TIP_SIZE[1] - 16], size: 20, bold: false,
    color: { r: 1, g: 0.957, b: 0.839, a: 1 }, alignment: 4, bestfit: true, min_size: 14, max_size: 20,
    overflow: 1, raycast: false });
  b.patchComponent(`${TIP}/Label`, T, { IsLocalizationKey: false, AllowAutomaticTranslation: false });
  return b;
}

module.exports = { apply, TIP };
if (require.main === module) {
  const b = apply(UIBuilder.read(FILE));
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ManualExplorationUI", entities: b.listEntities().length }));
}
