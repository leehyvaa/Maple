"use strict";
// Exploration history (HeadquartersUI REPORT) summary visibility. The SummaryCard panel was authored after the
// Body text it frames, so the card drew over the run summary and the top panel looked empty. The cards now draw
// first and the text after them; the detail scroll also takes the thin warehouse/engraving scrollbar instead of
// the flat 20px grey default.
// Usage: node tools/msw/builders/patch_run_history_report_order.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const R = "ScreenRoot/Window/ContentRoot/REPORT";
const b = UIBuilder.read(FILE);
const order = ["Title", "SummaryCard", "DetailCard", "ListCard", "Body", "Page", "ReportPreviousButton", "ReportNextButton"];
order.forEach((name, i) => b.patch(`${R}/${name}`, { display_order: i }));
b.patchComponent(`${R}/DetailCard/Scroll`, "MOD.Core.ScrollLayoutGroupComponent", {
  ScrollBarThickness: 8, ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 },
  ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.6, a: 0.35 },
});
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/HeadquartersUI", order }));
