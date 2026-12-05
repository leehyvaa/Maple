"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
function applyLabeledActions(builder, name) {
  // The promotion personality popup this also tinted was removed on 2026-10-21.
  if (name === "OperationsAdminUI") {
    patchAuthoredLayout(builder, "ScreenRoot/SafeArea/Window/CloseButton", { rect_size: [140, 88] });
  } else throw new Error("Unsupported labeled action owner: " + name);
  return builder;
}
module.exports = { applyLabeledActions };
if (require.main === module) {
  for (const name of ["OperationsAdminUI"]) {
    applyLabeledActions(UIBuilder.read(`ui/${name}.ui`), name).write(`ui/${name}.ui`);
  }
}
