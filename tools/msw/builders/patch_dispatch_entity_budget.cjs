"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function apply(builder) {
  const window = "ScreenRoot/Window/Content";
  removeRetiredSquadStep(builder);
  const dropList = `${window}/DungeonStep/DropPopup/List`;

  // Forty authored drop rows were only a capacity reservation. Keep one canonical row
  // and let the existing RecycleScrollView widget materialize the visible cells at runtime.
  if (!builder.find(`${dropList}/ItemTemplate`) && builder.find(`${dropList}/Item1`)) {
    builder.rename(`${dropList}/Item1`, "ItemTemplate");
  }
  if (builder.find(`${dropList}/ItemTemplate`)) {
    builder.patch(`${dropList}/ItemTemplate`, { enable: false });
  }
  for (let index = 2; index <= 40; index += 1) {
    const path = `${dropList}/Item${index}`;
    if (builder.find(path)) builder.remove(path);
  }
  builder.upsertComponent(`/ui/ExpeditionDispatchUI/${dropList}`, "script.RecycleScrollView", {
    ScrollingType: 1,
    CrossAxisItemCount: 1,
    ChildAlignmentType: 0,
    ScrollSensitivity: 1,
  });

  // The monster cell already owns a SpriteGUIRenderer; the extra Icon entity only
  // duplicated that render surface for each of the thirteen preview slots.
  const dungeonInfo = `${window}/DungeonStep/DungeonInfo`;
  for (const key of ["Boss", ...Array.from({ length: 12 }, (_, index) => `Monster${index + 1}`)]) {
    const icon = `${dungeonInfo}/${key}/Icon`;
    if (builder.find(icon)) builder.remove(icon);
  }

  // Keep the six numerical stat rows, but render label + value in the row itself.
  // Power keeps its dedicated gauge; the per-stat Value/Bar children are redundant.
  const analysis = `${window}/MembersStep/SquadAnalysis`;
  for (let index = 1; index <= 6; index += 1) {
    const value = `${analysis}/Stat${index}/Value`;
    const bar = `${analysis}/Stat${index}/Bar`;
    if (builder.find(value)) builder.remove(value);
    if (builder.find(bar)) builder.remove(bar);
  }

  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  apply(builder);
  builder.write("ui/ExpeditionDispatchUI.ui", { lint: true, strict: true, lint_verbose: true });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

function removeRetiredSquadStep(builder) {
  // The current entry/resume policy goes directly to DUNGEON or the active run.
  const retired = "ScreenRoot/Window/Content/SquadStep";
  if (builder.find(retired)) builder.remove(retired);
  return builder;
}

module.exports = { apply, removeRetiredSquadStep };
