"use strict";
// Operator console command candidates (2026-10-03 UI pass). Each row shows "keyword [scope/capability] - help",
// which wraps to four lines; with BestFit 20~24 the text could not shrink enough and ran over the glossy button rim.
// The row now best-fits down to 15 inside a 12/8 padding and ends long help with an ellipsis.
// OperatorCommandConsoleUI is a shared group: rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards so HubThemeCatalogLogic carries the new text settings.
// Usage: node tools/msw/builders/patch_operator_console_candidates.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "OperatorCommandConsoleUI" + ".ui");
const b = UIBuilder.read(FILE);
b.patchComponent("ScreenRoot/SafeArea/Window/CandidateList/ItemTemplate", "MOD.Core.TextGUIRendererComponent", {
  BestFit: true, MinSize: 15, MaxSize: 22, Overflow: 1,
  Padding: { left: 12, right: 12, top: 8, bottom: 8 },
});
// The export hint (y=-350, 36 high) overlapped the top of NextReportButton (y=-390, 88 high) by 22px; the report box
// gives up 28px at the bottom so the hint clears the button.
const U = "MOD.Core.UITransformComponent";
const keepScale = (p, edit) => {
  const t = b.getComponent(`/ui/OperatorCommandConsoleUI/${p}`, U);
  const ui = { ...t.UIScale }, scale = { ...t.Scale };
  b.patch(p, edit);
  b.patchComponent(p, U, { UIScale: ui, Scale: scale });
};
keepScale("ScreenRoot/SafeArea/Window/ReportOutput", { pos: [250, -116], rect_size: [940, 372] });
keepScale("ScreenRoot/SafeArea/Window/ExportHint", { pos: [250, -322], rect_size: [940, 36] });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/OperatorCommandConsoleUI", minSize: 15, overflow: "Ellipsis", exportHintY: -322 }));
