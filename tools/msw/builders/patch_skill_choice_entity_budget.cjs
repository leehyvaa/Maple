"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function apply(builder) {
  const radar = "ScreenRoot/Window/GrowthStats/Radar";
  for (let index = 0; index < 110; index += 1) {
    for (const prefix of ["ThemeFill", "ThemeFillAlt"]) {
      const path = `${radar}/${prefix}${index}`;
      if (builder.find(path)) builder.remove(path);
    }
  }
  for (let index = 0; index < 6; index += 1) {
    const edge = `${radar}/ThemeEdge${index}`;
    if (builder.find(edge)) builder.remove(edge);
  }
  if (!builder.find(`${radar}/ValueFill`)) {
    builder.polygon(`${radar}/ValueFill`, {
      points: [[0, 36], [-31, 18], [-31, -18], [0, -36], [31, -18], [31, 18]],
      color: { r: 0.22, g: 0.58, b: 0.52, a: 0.38 }, rect_size: [220, 220], enable: false,
    });
  }
  if (!builder.find(`${radar}/ValueOutline`)) {
    builder.line(`${radar}/ValueOutline`, {
      points: [
        { pos: [0, 36], color: "#2B827A", width: 3 },
        { pos: [-31, 18], color: "#2B827A", width: 3 },
        { pos: [-31, -18], color: "#2B827A", width: 3 },
        { pos: [0, -36], color: "#2B827A", width: 3 },
        { pos: [31, -18], color: "#2B827A", width: 3 },
        { pos: [31, 18], color: "#2B827A", width: 3 },
      ], loop: true, is_flexible: false, rect_size: [220, 220], enable: false,
    });
  }
  // RenderRadarSurface toggles renderer.Enable, so its owning entity must stay
  // enabled. Start the renderer hidden until Draw supplies the actual stats.
  builder.patch(`${radar}/ValueFill`, { enable: true });
  builder.patch(`${radar}/ValueOutline`, { enable: true });
  builder.setComponentEnabled(`${radar}/ValueFill`, "MOD.Core.PolygonGUIRendererComponent", false);
  builder.setComponentEnabled(`${radar}/ValueOutline`, "MOD.Core.LineGUIRendererComponent", false);
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/SkillChoiceUI.ui");
  apply(builder);
  builder.write("ui/SkillChoiceUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
