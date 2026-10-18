"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const HOME = "ScreenRoot/Window/ContentRoot/HOME";
const LEAGUE = `${HOME}/LeaguePanel`;

function apply(builder) {
  // Keep six column templates, not a space-padded text line. The runtime pool retains
  // the pre-budget layout (eb6e3b34^): 52-high highlights at a 54-unit row pitch.
  if (!builder.find(`${LEAGUE}/RowTemplate`) && builder.find(`${LEAGUE}/Row1`)) {
    builder.rename(`${LEAGUE}/Row1`, "RowTemplate");
  }
  if (!builder.find(`${LEAGUE}/RowEmblemTemplate`) && builder.find(`${LEAGUE}/Row1Emblem`)) {
    builder.rename(`${LEAGUE}/Row1Emblem`, "RowEmblemTemplate");
  }
  builder.patch(`${LEAGUE}/RowTemplate`, { anchor: "top-left", pivot: [0, 1], pos: [26, -122], rect_size: [924, 52] });
  builder.patch(`${LEAGUE}/RowEmblemTemplate`, { anchor: "top-left", pivot: [0, 1], pos: [86, -129], rect_size: [34, 34] });
  // Emblems are whole images: Simple, not 9-sliced (2026-10-18).
  builder.patchComponent(`${LEAGUE}/RowEmblemTemplate`, "MOD.Core.SpriteGUIRendererComponent", { Type: 0 });
  const textType = "MOD.Core.TextGUIRendererComponent";
  const columns = [
    ["Rank", 26, 60, 1], ["Name", 128, 280, 1],
    ["Played", 443, 80, 2], ["Points", 565, 80, 2], ["Score", 669, 220, 2],
  ];
  for (const [suffix, x, width, alignment] of columns) {
    const header = `${LEAGUE}/Column${suffix}`;
    if (!builder.find(header)) builder.text(header, "", { size: 26, color: "#F7C94B" });
    builder.patch(header, { anchor: "top-left", pivot: [0, 1], pos: [x, -78], rect_size: [width, 34], enable: true });
    builder.patchComponent(header, textType, { Text: `ui.league.column_${suffix.toLowerCase()}`, IsLocalizationKey: true,
      Font: "Maple", FontSize: 26, BestFit: false, HorizontalAlignment: alignment, VerticalAlignment: 512,
      FontColor: { r: 247 / 255, g: 201 / 255, b: 75 / 255, a: 1 } });
    if (suffix === "Rank") continue;
    const template = `${LEAGUE}/Row${suffix}Template`;
    if (!builder.find(template) && builder.find(`${LEAGUE}/Row1${suffix}`)) builder.rename(`${LEAGUE}/Row1${suffix}`, `Row${suffix}Template`);
    if (!builder.find(template)) builder.text(template, "", { size: 28, color: "#FFF7E8" });
    builder.patch(template, { anchor: "top-left", pivot: [0, 1], pos: [x, -122], rect_size: [width, 48], enable: false });
    builder.patchComponent(template, textType, { Font: "Maple", FontSize: 28, BestFit: false,
      HorizontalAlignment: alignment, VerticalAlignment: 512, Overflow: 2 });
  }
  for (const template of [`${LEAGUE}/RowTemplate`, `${LEAGUE}/RowEmblemTemplate`]) {
    if (builder.find(template)) builder.patch(template, { enable: false });
  }
  for (let row = 2; row <= 12; row += 1) {
    for (const suffix of ["", "Emblem", "Name", "Played", "Points", "Score"]) {
      const path = `${LEAGUE}/Row${row}${suffix}`;
      if (builder.find(path)) builder.remove(path);
    }
  }

  // The legacy space-padded caption is hidden; individual captions align with the cells.
  if (builder.find(`${LEAGUE}/HeaderText`)) builder.patch(`${LEAGUE}/HeaderText`, { enable: false });
  const missionIcon = "ScreenRoot/Window/ObjectivesButton/ThemeIcon";
  if (!builder.find(missionIcon)) {
    builder.sprite(missionIcon, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-79, 0],
      rect_size: [64, 64], image_ruid: "1f9ebeb558524b3ab58aa1858247f565", sprite_type: 0,
      color: "#FFFFFF", raycast: false });
  }

  // Preserve authored navigation icons, notification art, and header decorations.
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/HeadquartersUI.ui");
  apply(builder);
  builder.write("ui/HeadquartersUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
