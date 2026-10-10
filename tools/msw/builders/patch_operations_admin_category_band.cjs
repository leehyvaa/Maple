"use strict";
// Operations admin top band (2026-10-03). patch_remaining_ui_qa.cjs grew PageHost to 880 and lifted the grid's
// search/section row to window y=274, straight through CategoryBar (window y=225, 88-tall items) and the column
// headers, so every grid page drew the category tabs over the search row. The bar now owns the strip under
// PageHint: 64-tall visual tabs (88-tall invisible TouchArea, the same pattern as the 58-tall search buttons),
// narrowed so the fifth tab ends left of PrimaryAction on the hint line. The grid below keeps hit areas
// adjacent but never overlapping: search/sections 258, filter chip/identity between, headers 160, five 88-tall
// rows from 72 at a 96 pitch, pager -408 (its TouchArea ends on the window's bottom edge). PlaceGrid and
// EnsureGridRows in OperatorWorkspaceViewSupportLogic.mlua mirror the header/row values at runtime.
// The header UI tour button sat on top of the environment/actor labels; the labels move left of it.
// Idempotent. Usage: node tools/msw/builders/patch_operations_admin_category_band.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");
const { hitAreaSize } = require("./patch_touch_hit_area.cjs");

const W = "ScreenRoot/SafeArea/Window", G = W + "/PageHost/GridPage";
const move = (b, p, y) => layout(b, p, { pos: [b.getComponent(p, "MOD.Core.UITransformComponent").anchoredPosition.x, y] });

function touchArea(b, p) {
  const size = hitAreaSize(b, p);
  if (b.find(p + "/TouchArea")) layout(b, p + "/TouchArea", { rect_size: size });
  else b.sprite(p + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: size, alpha: 0, raycast: true });
}

function applyOperationsAdminCategoryBand(b) {
  layout(b, W + "/CategoryBar", { pos: [10, 298], rect_size: [1208, 64] });
  for (let i = 1; i <= 5; i++) {
    const item = `${W}/CategoryBar/Item${i}`;
    layout(b, item, { pos: [(i - 3) * 244, 0], rect_size: [232, 64] });
    touchArea(b, item);
  }
  for (const n of ["SearchExact", "SearchName", "SearchButton", "RefreshButton", "FilterButton", "SearchInput"]) move(b, `${G}/${n}`, 258);
  for (let i = 0; i <= 9; i++) move(b, `${G}/Section${i}`, 258);
  move(b, G + "/SearchLabel", 230);
  move(b, G + "/Identity", 206);
  move(b, G + "/FilterChip", 198);
  for (const n of ["HeadCode", "HeadName", "HeadLevel", "HeadGold", "HeadCrystal", "HeadToken", "HeadMembers", "HeadState"]) move(b, `${G}/${n}`, 160);
  move(b, G + "/RowTemplate", 72);
  for (let i = 1; i <= 5; i++) if (b.find(`${G}/Row${i}`)) move(b, `${G}/Row${i}`, 72 - (i - 1) * 96);
  move(b, G + "/FilterEditor", 48);
  move(b, G + "/Empty", -34);
  for (const n of ["PrevPage", "NextPage", "PageCount", "Coverage"]) move(b, `${G}/${n}`, -408);
  // The tour button stays just before the close button; the right-aligned status labels slide left to make room.
  // The published client's friends/menu buttons own the screen's top-right ~224px (UILargeScreenLayoutLogic
  // SystemMenuReserve), so the close button ends at window x 710 (screen 1670) and the tour button follows it.
  if (b.find(W + "/OpsHeader/UITourButton")) b.remove(W + "/OpsHeader/UITourButton");
  layout(b, W + "/CloseButton", { pos: [640, 452] });
  layout(b, W + "/OpsEnv", { pos: [-130, 452] });
  layout(b, W + "/OpsActor", { pos: [215, 452] });
  require('./patch_operator_mail_asset_grid.cjs').alignMailAssetGrid(b);
  return b;
}

module.exports = { applyOperationsAdminCategoryBand };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "OperationsAdminUI" + ".ui");
  const b = UIBuilder.read(file);
  applyOperationsAdminCategoryBand(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/OperationsAdminUI", categoryBand: true }));
}
