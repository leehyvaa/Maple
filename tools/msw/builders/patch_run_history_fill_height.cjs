"use strict";
// Exploration history (HeadquartersUI REPORT) height (2026-10-03). The 834-tall REPORT panel kept the shared
// ContentRoot's vertical fit (UISafeContentLayoutLogic only widens), so it ended 144 units above the screen bottom
// and the hub looked cut off under it. REPORT now runs from the header edge to 28 units above the bottom: the top
// row (title, summary) stays where it was on screen, the list and detail cards take the extra height, the six
// history rows spread to a 120 pitch, and the pager follows the new bottom edge.
// Idempotent. Usage: node tools/msw/builders/patch_run_history_fill_height.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");

const R = "ScreenRoot/Window/ContentRoot/REPORT";

function applyRunHistoryFillHeight(b) {
  // ContentRoot sits 21 above centre; -61 puts the 952-tall panel's top on the 102-tall header.
  layout(b, R, { pos: [0, -61], rect_size: [1488, 952] });
  layout(b, `${R}/Title`, { pos: [0, 421] });
  layout(b, `${R}/SummaryCard`, { pos: [190, 285] });
  layout(b, `${R}/Body`, { pos: [190, 285] });
  layout(b, `${R}/DetailCard`, { pos: [190, -89], rect_size: [1070, 542] });
  layout(b, `${R}/DetailCard/Scroll`, { rect_size: [1030, 518] });
  layout(b, `${R}/DetailCard/Scroll/Details`, { rect_size: [990, 502] });
  layout(b, `${R}/ListCard`, { pos: [-545, 7], rect_size: [350, 732] });
  for (let i = 1; i <= 6; i++) layout(b, `${R}/ListCard/Row${i}`, { pos: [0, 300 - (i - 1) * 120], rect_size: [322, 108] });
  for (const n of ["Page", "ReportPreviousButton", "ReportNextButton"]) {
    const x = b.getComponent(`${R}/${n}`, "MOD.Core.UITransformComponent").anchoredPosition.x;
    layout(b, `${R}/${n}`, { pos: [x, -418] });
  }
  return b;
}

module.exports = { applyRunHistoryFillHeight };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "HeadquartersUI" + ".ui");
  const b = UIBuilder.read(file);
  applyRunHistoryFillHeight(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", runHistoryHeight: 952 }));
}
