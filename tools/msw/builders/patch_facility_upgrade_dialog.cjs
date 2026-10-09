"use strict";
// Facility upgrade quote layout + dialog order (2026-10-09). The layout itself lives in
// lib/facility_upgrade_dialog_ui.cjs and is re-applied by every project UIBuilder write; this entry point only
// rewrites FacilityManagementUI so the policy lands without regenerating the whole screen.
// Usage: node tools/msw/builders/patch_facility_upgrade_dialog.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const file = path.resolve(__dirname, "../../..", "ui", "FacilityManagementUI" + ".ui");
const b = UIBuilder.read(file);
b.write(file, { lint: true, strict: true });
const check = UIBuilder.read(file);
const W = "/ui/FacilityManagementUI/ScreenRoot/Window";
const depth = W.split("/").length + 1;
const order = check.listEntities().filter(e => e.path.startsWith(W + "/") && e.path.split("/").length === depth)
  .map(e => [check.find(e.path).jsonString.displayOrder, e.name]).sort((x, y) => x[0] - y[0]);
if (order[order.length - 1][1] !== "FacilityDialog") throw new Error("FacilityDialog must be the last window child");
for (const p of ["Upgrade/Level/After", "Upgrade/Benefits/Row5/After", "Upgrade/Costs/Cost6/Short"]) {
  if (!check.find("ScreenRoot/Window/FacilityDialog/Panel/" + p)) throw new Error("missing " + p);
}
console.log(JSON.stringify({ output: "ui/FacilityManagementUI", order: order.map(o => o[1]).slice(-3) }));
