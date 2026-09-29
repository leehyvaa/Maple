"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const CAPTIONS = {
  Eyebrow: "eyebrow", InputHint: "input_hint",
  "LockPanel/Hint": "lock_hint", "LockPanel/LegendGood": "lock_good",
  "LockPanel/LegendPerfect": "lock_perfect", "LockPanel/SideNoteLeft": "lock_pins",
  "LockPanel/SideNoteRight": "lock_precision", "MiningPanel/Hint": "mining_hint",
  "MiningPanel/OreLabel": "ore_label", "MiningPanel/OreSubLabel": "mining_rounds",
  "MiningPanel/QualityLabel": "quality_label", "MiningPanel/QualitySubLabel": "quality_hint",
  "SpikePanel/Hint": "spike_hint", "SpikePanel/PhaseLabel": "spike_phase",
  "ArrowPanel/Hint": "arrow_hint", "ArrowPanel/PhaseLabel": "arrow_phase",
};

function apply(builder) {
  // Preserve authored visuals: these shapes carry gameplay cues and grade information.
  // Kept as a compatibility entry point for existing build chains.
  for (const [part, key] of Object.entries(CAPTIONS)) {
    const target = `ScreenRoot/ActivityRoot/MiniGamePopup/${part}`;
    if (builder.find(target)) builder.patchComponent(target, "MOD.Core.TextGUIRendererComponent", {
      Text: `ui.minigame.visual.${key}`, IsLocalizationKey: true,
    });
  }
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ManualExplorationUI.ui");
  apply(builder);
  builder.write("ui/ManualExplorationUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply, CAPTIONS };
