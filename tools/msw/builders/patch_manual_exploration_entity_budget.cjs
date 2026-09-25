"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function removeIfPresent(builder, path) {
  if (builder.find(path)) builder.remove(path);
}

function apply(builder) {
  const popup = "ScreenRoot/ActivityRoot/MiniGamePopup";

  // Keep the functional timing/status controls and remove theme-only chrome.
  for (const name of [
    "HeaderGem", "HeaderPlate", "HeaderRule", "HeaderRuleRight", "OuterFrame", "InnerFrame",
    "WellEdge", "Eyebrow", "InputHint", "Rivet1", "Rivet2", "Rivet3", "Rivet4",
    "ActionButton/TopShine",
  ]) removeIfPresent(builder, `${popup}/${name}`);

  const lock = `${popup}/LockPanel`;
  for (const name of [
    "Hint", "LegendGood", "LegendPerfect", "SideNoteLeft", "SideNoteRight",
    "Track/OuterRim", "Track/InnerRim", "Track/Dial", "Track/Target", "Track/Needle/Tip",
    "Track/Mechanism/Edge", "Track/Mechanism/Shackle", "Track/Mechanism/Body",
    "Track/Mechanism/Face", "Track/Mechanism/Keyhole", "Track/Mechanism/KeySlot",
  ]) removeIfPresent(builder, `${lock}/${name}`);
  for (let index = 1; index <= 48; index += 1) removeIfPresent(builder, `${lock}/Track/Tick${index}`);

  const mining = `${popup}/MiningPanel`;
  for (const name of [
    "OreLabel", "OreSubLabel", "QualityLabel", "QualitySubLabel", "Hint", "Impact",
    "Gauge/Inset", "Gauge/Needle/Head", "OreArt/Shadow", "OreArt/RockFacet",
    "OreArt/Sparkle1", "OreArt/Sparkle2", "OreArt/Sparkle3", "OreArt/Sparkle4",
  ]) removeIfPresent(builder, `${mining}/${name}`);
  for (let index = 1; index <= 21; index += 1) removeIfPresent(builder, `${mining}/Gauge/Tick${index}`);
  for (let index = 1; index <= 3; index += 1) removeIfPresent(builder, `${mining}/OreArt/Crystal${index}`);

  const spike = `${popup}/SpikePanel`;
  for (const name of ["Board", "Hint", "PhaseLabel", "DragCursor/Halo", "DragCursor/Core"]) {
    removeIfPresent(builder, `${spike}/${name}`);
  }
  for (let index = 1; index <= 12; index += 1) {
    removeIfPresent(builder, `${spike}/Cell${index}/Bevel`);
    removeIfPresent(builder, `${spike}/Cell${index}/Rune`);
  }

  const arrow = `${popup}/ArrowPanel`;
  removeIfPresent(builder, `${arrow}/Arena`);
  for (const name of [
    "PhaseLabel", "Hint", "Player/Halo", "Player/Shadow", "Player/Cloak", "Player/Hood",
    "Player/Face", "Player/Eyes", "Player/Buckle", "HitFlash/Ring",
  ]) removeIfPresent(builder, `${arrow}/${name}`);
  for (let index = 1; index <= 8; index += 1) removeIfPresent(builder, `${arrow}/HitFlash/Ray${index}`);
  for (let index = 1; index <= 6; index += 1) {
    removeIfPresent(builder, `${arrow}/Telegraph${index}/Lane`);
    removeIfPresent(builder, `${arrow}/Telegraph${index}/Warning`);
    removeIfPresent(builder, `${arrow}/Arrow${index}/Head`);
    removeIfPresent(builder, `${arrow}/Arrow${index}/Fletch`);
    removeIfPresent(builder, `${arrow}/Arrow${index}/Shine`);
  }

  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ManualExplorationUI.ui");
  apply(builder);
  builder.write("ui/ManualExplorationUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
