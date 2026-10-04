"use strict";
// Warehouse equipment detail empty state (2026-10-03). Until an item is selected the authored CurrentPanel showed
// a level chip, a white icon disc, an empty stat scroll with its bar and three blank engraving rows under the
// "현재 장비" title. They are authored hidden; WarehousePresentationLogic.RenderEquipmentDetail enables them
// only for a selected item. Idempotent.
// Usage: node tools/msw/builders/patch_warehouse_detail_empty.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
const P = "ScreenRoot/Window/EquipmentTab/CurrentPanel";
const HIDDEN = ["ItemIcon", "EquipmentLevel", "StatsScroll", "Engraving1", "Engraving2", "Engraving3"];

function applyWarehouseDetailEmpty(b) {
  for (const name of HIDDEN) b.patch(`${P}/${name}`, { enable: false });
  return b;
}

module.exports = { applyWarehouseDetailEmpty, HIDDEN };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyWarehouseDetailEmpty(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI", hidden: HIDDEN }));
}
