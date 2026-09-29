"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const RADAR = "ScreenRoot/Window/CharacterTab/DetailPanel/Radar";
const LEGACY = /^(?:ThemeFill(?:Alt)?\d+|ThemeEdge\d+|ThemeGrid\d+_\d+|ThemeSpoke\d+)$/;
function applyMaintenanceRadarGeometry(b) {
  // The presenter already fills these native renderers. Entity.Enable must also
  // be true: changing only renderer.Enable cannot activate a disabled entity.
  for (const name of ["ValueFill", "ValueOutline", ...Array.from({ length: 4 }, (_, i) => `Ring${i + 1}`),
    ...Array.from({ length: 6 }, (_, i) => `Spoke${i}`)]) {
    const p = `${RADAR}/${name}`;
    if (!b.find(p)) throw new Error(`Missing native radar geometry: ${p}`);
    b.patch(p, { enable: true });
    if (/^(?:Ring|Spoke)/.test(name)) {
      const type = "MOD.Core.LineGUIRendererComponent";
      const line = b.getComponent(p, type);
      const rgb = name.startsWith("Ring") ? [188, 215, 239] : [208, 227, 242];
      b.patchComponent(p, type, { Enable: true, Points: line.Points.map(point => ({ ...point,
        Color: { r: rgb[0] / 255, g: rgb[1] / 255, b: rgb[2] / 255, a: 1 },
        Width: name.startsWith("Ring") ? 1.5 : 1,
      })) });
    }
  }
  const prefix = b.find(RADAR).path + "/";
  for (const entry of b.listEntities()) {
    if (entry.path.startsWith(prefix) && LEGACY.test(entry.path.slice(prefix.length))) b.remove(entry.path);
  }
  return b;
}
module.exports = { applyMaintenanceRadarGeometry, RADAR, LEGACY };
if (require.main === module) applyMaintenanceRadarGeometry(UIBuilder.read("ui/ExpeditionMaintenanceUI.ui")).write("ui/ExpeditionMaintenanceUI.ui");
