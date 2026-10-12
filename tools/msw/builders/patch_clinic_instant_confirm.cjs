"use strict";
// Clinic instant-complete confirmation as an S cost-confirm popup (2026-10-11).
// The old INSTANT mode reused the 1100x820 M FacilityDialog/Panel with one "비용/보유" paragraph. It now opens
// FacilityDialog/CostConfirmPanel (760x480): title, 보유 메소 / 소모 메소 rows with the meso icon, the question
// "메소를 소모해 치료를 즉시 완료할까요?" and [예] [아니오]. The layout lives in lib/cost_confirm_panel_ui.cjs and is
// re-applied by every project UIBuilder write (scout_confirmation_ui.cjs); this entry point only rewrites
// FacilityManagementUI so the panel lands without regenerating the whole screen. Re-runnable.
// Usage: node tools/msw/builders/patch_clinic_instant_confirm.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const file = path.resolve(__dirname, "../../..", "ui", "FacilityManagementUI" + String.fromCharCode(46) + "ui");
UIBuilder.read(file).write(file, { lint: true, strict: true });

const check = UIBuilder.read(file);
const P = "ScreenRoot/Window/FacilityDialog/CostConfirmPanel";
const required = ["Title", "Cost/Row1/Icon", "Cost/Row1/Label", "Cost/Row1/Amount", "Cost/Row2/Amount", "Question", "Yes", "No", "Close/Icon"];
for (const p of required) if (!check.find(P + "/" + p)) throw new Error("missing " + P + "/" + p);
const panel = check.find(P).jsonString;
if (panel.enable !== false) throw new Error("CostConfirmPanel must stay hidden until RenderDialog shows it");
const size = check.listEntities().find(e => e.path.endsWith("/FacilityDialog/CostConfirmPanel")).size;
if (size[0] !== 760) throw new Error("CostConfirmPanel must keep the S popup width 760, got " + size[0]);
for (const p of ["ScoutPanel", "Panel/Upgrade/Costs/Cost6/Short"]) {
  if (!check.find("ScreenRoot/Window/FacilityDialog/" + p)) throw new Error("shared dialog part lost: " + p);
}
console.log(JSON.stringify({ output: "ui/FacilityManagementUI", panel: P, size }));
