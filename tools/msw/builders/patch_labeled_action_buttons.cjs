"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
function applyLabeledActions(builder, name) {
  if (name === "ExpeditionMaintenanceUI") {
    for (const name of ["CloseButton", "RetryButton"]) {
      builder.patchComponent("ScreenRoot/PromotionPersonalityPopup/Window/" + name,
        "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 1 } });
    }
  } else if (name === "OperationsAdminUI") {
    patchAuthoredLayout(builder, "ScreenRoot/SafeArea/Window/CloseButton", { rect_size: [140, 88] });
  } else throw new Error("Unsupported labeled action owner: " + name);
  return builder;
}
module.exports = { applyLabeledActions };
if (require.main === module) {
  for (const name of ["ExpeditionMaintenanceUI", "OperationsAdminUI"]) {
    applyLabeledActions(UIBuilder.read(`ui/${name}.ui`), name).write(`ui/${name}.ui`);
  }
}
