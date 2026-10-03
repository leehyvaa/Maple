"use strict";
// League match settlement score breakdown (2026-10-03 UI pass). The expedition-token row was retired at runtime
// (LeagueMatchSettlementUILogic.RenderPlayerSummary hides TokenLabel/TokenValue) but kept its 44px slot, leaving a
// blank line between the resource and rival rows. The four live rows now share one 52px pitch and the token row is
// authored hidden.
// LeagueMatchSettlementUI is a shared group: rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards so HubThemeCatalogLogic carries the new geometry.
// Usage: node tools/msw/builders/patch_league_settlement_breakdown.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "LeagueMatchSettlementUI" + ".ui");
const P = "ScreenRoot/Window/PlayerSummary/BreakdownPanel";
const U = "MOD.Core.UITransformComponent";
const b = UIBuilder.read(FILE);
const keepScale = (p, edit) => {
  const t = b.getComponent(`/ui/LeagueMatchSettlementUI/${p}`, U);
  const ui = { ...t.UIScale }, scale = { ...t.Scale };
  b.patch(p, edit);
  b.patchComponent(p, U, { UIScale: ui, Scale: scale });
};
const rows = [["Base", 128], ["Resource", 76], ["RivalDefeat", 24], ["BossBonus", -28]];
for (const [name, y] of rows) {
  keepScale(`${P}/${name}Label`, { pos: [30, y] });
  keepScale(`${P}/${name}Value`, { pos: [-30, y] });
}
keepScale(`${P}/Divider`, { pos: [0, -84] });
keepScale(`${P}/TotalLabel`, { pos: [30, -136] });
keepScale(`${P}/TotalValue`, { pos: [-30, -136] });
for (const name of ["TokenLabel", "TokenValue"]) b.patch(`${P}/${name}`, { enable: false });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/LeagueMatchSettlementUI", pitch: 52, tokenRow: "hidden" }));
