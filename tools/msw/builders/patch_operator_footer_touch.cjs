"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const W = "ScreenRoot/SafeArea/Window";
// Result and bulk-result groups are mutually exclusive in OperatorWorkspaceUILogic.
const GROUPS = [
  ["ConfirmPopup", ["CancelButton", "ConfirmButton"]],
  ["PageHost/ActionPage", ["ReviewButton", "CommitButton"]],
  ["PageHost/ExportPage", ["Prev", "Next"]],
  ["PageHost/ResultPage", ["StatusButton", "AccountButton", "AuditButton"]],
  ["PageHost/ResultPage", ["BulkRun", "BulkPause", "BulkStatus"]],
];
const TARGETS = GROUPS.flatMap(([parent, names]) => names.map(name => `${W}/${parent}/${name}`));
function applyOperatorFooterTouch(b) {
  for (const p of TARGETS) {
    const t = b.getComponent(p, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(b, p, { rect_size: [t.RectSize.x, 88] });
  }
  return b;
}
module.exports = { applyOperatorFooterTouch, W, GROUPS, TARGETS };
if (require.main === module) applyOperatorFooterTouch(UIBuilder.read("ui/OperationsAdminUI.ui")).write("ui/OperationsAdminUI.ui");
