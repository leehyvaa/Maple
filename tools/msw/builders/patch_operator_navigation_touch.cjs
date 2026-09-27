"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const WINDOW = "ScreenRoot/SafeArea/Window";
const NAV = ["NavAccounts", "NavCases", "NavEvents", "NavMail", "NavAudit", "NavTools"];
const TARGETS = [...NAV, "BackButton"];
function applyNavigationTouch(builder) {
  for (const name of TARGETS) {
    const path = `${WINDOW}/${name}`;
    const transform = builder.getComponent(path, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(builder, path, { rect_size: [transform.RectSize.x, 88] });
  }
  return builder;
}
module.exports = { applyNavigationTouch, WINDOW, NAV, TARGETS };
if (require.main === module) applyNavigationTouch(UIBuilder.read("ui/OperationsAdminUI.ui")).write("ui/OperationsAdminUI.ui");
