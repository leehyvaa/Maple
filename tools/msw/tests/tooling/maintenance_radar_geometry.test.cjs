"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyMaintenanceRadarGeometry, RADAR, LEGACY } = require("../../builders/patch_maintenance_radar_geometry.cjs");
test("maintenance radar reuses native geometry and removes only duplicate scan sprites", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const prefix = b.find(RADAR).path + "/";
  // Include a similarly named unrelated child to prove removal is bounded.
  b.empty(RADAR + "/ThemeFillAnnotation");
  for (let i = 0; i < 110; i++) for (const p of ["ThemeFill", "ThemeFillAlt"]) {
    if (!b.find(`${RADAR}/${p}${i}`)) b.empty(`${RADAR}/${p}${i}`);
  }
  for (let i = 0; i < 6; i++) {
    for (const n of [`ThemeEdge${i}`, `ThemeSpoke${i}`, ...[1, 2, 3, 4].map(r => `ThemeGrid${r}_${i}`)]) {
      if (!b.find(`${RADAR}/${n}`)) b.empty(`${RADAR}/${n}`);
    }
  }
  const before = structuredClone(b.build());
  const expected = structuredClone(before);
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => !(e.path.startsWith(prefix) && LEGACY.test(e.path.slice(prefix.length))));
  for (const e of expected.ContentProto.Entities) {
    if (!e.path.startsWith(prefix)) continue;
    const name = e.path.slice(prefix.length);
    if (/^(?:ValueFill|ValueOutline|Ring[1-4]|Spoke[0-5])$/.test(name)) e.jsonString.enable = true;
    if (/^(?:Ring[1-4]|Spoke[0-5])$/.test(name)) {
      const line = e.jsonString['@components'].find(x => x['@type'] === 'MOD.Core.LineGUIRendererComponent');
      line.Enable = true;
      const rgb = name.startsWith('Ring') ? [188, 215, 239] : [208, 227, 242];
      for (const p of line.Points) {
        p.Color = { r: rgb[0] / 255, g: rgb[1] / 255, b: rgb[2] / 255, a: 1 };
        p.Width = name.startsWith('Ring') ? 1.5 : 1;
      }
    }
  }
  applyMaintenanceRadarGeometry(b);
  assert.equal(before.ContentProto.Entities.length - b.listEntities().length, 256);
  assert.deepEqual(b.build(), expected); // Includes all UUIDs, axis labels, points, anchors and other UI.
  for (const name of ['ValueFill', 'ValueOutline']) assert.equal(b.find(`${RADAR}/${name}`).jsonString.enable, true);
  applyMaintenanceRadarGeometry(b);
  assert.deepEqual(b.build(), expected);
});
