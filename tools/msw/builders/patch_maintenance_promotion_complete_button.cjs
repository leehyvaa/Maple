"use strict";
// Maintenance quick panel 완료 (promotion claim) button: the 156px button-secondary original sliced into a short
// 0.4-scale control drew small blocky seams on its left and right edges (2026-10-18 playtest). Use the slice-safe
// 64x72 copy with eased 28px borders, like the other small maintenance buttons. Idempotent.
// Usage: node tools/msw/builders/patch_maintenance_promotion_complete_button.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { safeButtonFor } = require("./lib/ui_nine_slice_policy.cjs");
const root = path.resolve(__dirname, "../../..");

const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const BUTTON = "ScreenRoot/Window/Gallery/Quick/Promotion/Instant";

function patchPromotionCompleteButton(b) {
  if (!b.find(BUTTON)) throw new Error("Missing " + BUTTON);
  const current = b.getComponent(BUTTON, SPRITE).ImageRUID.DataId;
  const safe = safeButtonFor[current] || current;
  if (!Object.values(safeButtonFor).includes(safe)) throw new Error("No slice-safe copy for " + current);
  b.patchComponent(BUTTON, SPRITE, { ImageRUID: { DataId: safe }, Type: 1 });
  return b;
}

module.exports = { patchPromotionCompleteButton, BUTTON };
if (require.main === module) {
  const file = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
  patchPromotionCompleteButton(UIBuilder.read(file)).write(file);
}
