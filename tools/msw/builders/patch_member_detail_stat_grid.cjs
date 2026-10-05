"use strict";
// Member detail growth tab, custom-policy stat grid (2026-10-03 UI pass).
// - PrimaryHeading sat at y=312 on the top border of Surface/Right (314..-306); it now shares the left panel's
//   title line (y=274) and both stat groups are re-spaced on an 84 pitch inside the panel.
// - Primary/Secondary show selection by swapping parts at runtime, so they author no tint transition: a ColorTint
//   disable before MaintenanceDetailLayoutLogic switched them to None froze grey on every stat button.
// Usage: node tools/msw/builders/patch_member_detail_stat_grid.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "ExpeditionMaintenanceUI" + ".ui");
const G = "ScreenRoot/Window/GrowthTab";
const U = "MOD.Core.UITransformComponent";
function applyMemberDetailStatGrid(b) {
  const keepScale = (p, edit) => {
    const t = b.getComponent(`/ui/ExpeditionMaintenanceUI/${p}`, U);
    const ui = { ...t.UIScale }, scale = { ...t.Scale };
    b.patch(p, edit);
    b.patchComponent(p, U, { UIScale: ui, Scale: scale });
  };
  keepScale(`${G}/PrimaryHeading`, { pos: [532, 274], rect_size: [544, 32] });
  keepScale(`${G}/SecondaryHeading`, { pos: [532, -22], rect_size: [544, 32] });
  for (let i = 0; i < 6; i++) {
    const x = i % 2 === 0 ? 392 : 672, row = Math.floor(i / 2);
    keepScale(`${G}/Primary${i}`, { pos: [x, 214 - row * 84], rect_size: [264, 56] });
    keepScale(`${G}/Secondary${i}`, { pos: [x, -84 - row * 84], rect_size: [264, 50] });
    for (const kind of ["Primary", "Secondary"]) b.patchComponent(`${G}/${kind}${i}`, "MOD.Core.ButtonComponent", { Transition: 0 });
  }
  return b;
}
module.exports = { applyMemberDetailStatGrid };
if (require.main === module) {
  applyMemberDetailStatGrid(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI", primaryHeadingY: 274, pitch: 84 }));
}
