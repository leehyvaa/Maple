"use strict";
// Thin scrollbar pass (2026-10-03). These scroll views still had the 20px default bar (grey 0.5 handle on a
// 40% white track) that reads as a flat dark slab on the blue-sky panels. They take the warehouse/engraving
// style from patch_dispatch_popup_order.cjs: 8px, no track, translucent slate handle. Idempotent.
// Usage: node tools/msw/builders/patch_thin_scrollbars.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const THIN = { ScrollBarThickness: 8, ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 },
  ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.6, a: 0.35 } };
const TARGETS = [
  ["TransferMarketUI", "ScreenRoot/Window/DetailPanel/InfoScroll"],
  ["SupportInquiryUI", "ScreenRoot/Window/Form/NoticePopup/Card/Content"],
  ["OperationsAdminUI", "ScreenRoot/SafeArea/Window/Content/PlayerScroll"],
];

function applyThinScrollbars(b, entity) {
  b.patchComponent(entity, "MOD.Core.ScrollLayoutGroupComponent", THIN);
  return b;
}

module.exports = { applyThinScrollbars, THIN, TARGETS };

if (require.main === module) {
  for (const [name, entity] of TARGETS) {
    const file = path.join(root, "ui", name + ".ui");
    const b = UIBuilder.read(file);
    applyThinScrollbars(b, entity);
    b.write(file, { lint: true, strict: true });
  }
  console.log(JSON.stringify({ output: TARGETS.map(([n]) => "ui/" + n), thinScrollbars: TARGETS.length }));
}
