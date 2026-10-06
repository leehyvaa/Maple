"use strict";
// HOME league standings: a promotion/relegation band template (cloned per row by
// HeadquartersLeaguePresenterLogic.EnsureRows as Row<n>Zone and tinted green/red at runtime) and a
// rule legend at the panel's top-right ("상위 2위 승격 · 11위 이하 강등"). The band shares RowTemplate's
// rect so it lines up with the 54-unit row pitch; it is pushed under every cell at runtime.
// Usage: node tools/msw/builders/patch_home_league_zone_bands.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");
const panel = "ScreenRoot/Window/ContentRoot/HOME/LeaguePanel";
const DEFAULT_SLICED = "2860136c06ab075439721c027de365af";

function positionLeagueZoneLegend(b) {
  b.patch(`${panel}/ZoneLegend`, {
    anchor: "top-right", pivot: [1, 1], pos: [-26, -16], rect_size: [340, 52],
  });
  b.patchComponent(`${panel}/ZoneLegend`, "MOD.Core.TextGUIRendererComponent", {
    HorizontalAlignment: 4, VerticalAlignment: 512, FontSize: 23, BestFit: true, MinSize: 16, MaxSize: 23,
  });
  return b;
}

function patchLeagueZoneBands(b) {
  const row = b.getComponent(`${panel}/RowTemplate`, "MOD.Core.UITransformComponent");
  if (!row) throw new Error("RowTemplate missing; run patch_headquarters_entity_budget.cjs first");
  b.sprite(`${panel}/RowZoneTemplate`, {
    anchor: "top-left", pivot: [0, 1], pos: [26, -122], rect_size: [924, 52],
    image_ruid: DEFAULT_SLICED, sprite_type: 1, color: { r: 1, g: 1, b: 1, a: 0.3 }, raycast: false, enable: false,
  });
  b.text(`${panel}/ZoneLegend`, "", {
    anchor: "top-right", pivot: [1, 1], pos: [-26, -16], rect_size: [340, 52], size: 23, color: "#FFF7E8",
    alignment: 3, enable: false,
  });
  b.patchComponent(`${panel}/ZoneLegend`, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontSize: 23, BestFit: false, IsRichText: true, HorizontalAlignment: 1, VerticalAlignment: 512,
  });
  return positionLeagueZoneLegend(b);
}

module.exports = { patchLeagueZoneBands, positionLeagueZoneLegend };
if (require.main === module) {
  const file = path.join(root, "ui", "HeadquartersUI" + ".ui");
  patchLeagueZoneBands(UIBuilder.read(file)).write(file);
}
