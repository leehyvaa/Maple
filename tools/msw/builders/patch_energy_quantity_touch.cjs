"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const P = "ScreenRoot/EnergyPurchasePopup/Panel";
function applyEnergyQuantityTouch(b) {
  for (const name of ["Minus", "Plus"]) patchAuthoredLayout(b, `${P}/QuantityRow/${name}`, { rect_size: [88, 88] });
  patchAuthoredLayout(b, `${P}/QuantityRow/Count`, { rect_size: [152, 72] });
  return b;
}
module.exports = { applyEnergyQuantityTouch, P };
if (require.main === module) applyEnergyQuantityTouch(UIBuilder.read("ui/HeadquartersUI.ui")).write("ui/HeadquartersUI.ui");
