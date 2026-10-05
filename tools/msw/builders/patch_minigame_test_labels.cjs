"use strict";
// Maker minigame tester static labels (2026-10-03). The old LocalizedUIBindingData rows filled these empty texts at
// runtime; after the native-localization switch (8db0084f) STATIC rows are only an authoring index, so the title,
// kind tabs, Apply/Start, the isolation note and the sense label rendered blank. Each static label now carries its
// locale key natively; generate_localized_ui_bindings.cjs rebuilds the STATIC index rows from these keys.
// Labels the tester rewrites at runtime (PrimaryRow/Label, Description, Grade, Theme, Preview) stay dynamic.
// Idempotent: rerunning rewrites the same keys.
// Usage: node tools/msw/builders/patch_minigame_test_labels.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.resolve(__dirname, "../../..", "ui", "MiniGameTestUI" + ".ui");
const LABELS = {
  Title: "title", MINING: "MINING", LOCKPICK: "LOCKPICK", SPIKE_PATH: "SPIKE_PATH", ARROW_DODGE: "ARROW_DODGE",
  Apply: "apply", Start: "start", Note: "isolated", "SenseRow/Label": "sense",
};
const b = UIBuilder.read(FILE);
for (const [entity, key] of Object.entries(LABELS)) {
  b.patchComponent(`ScreenRoot/Window/${entity}`, "MOD.Core.TextGUIRendererComponent", {
    Text: `ui.minigame.test.${key}`, IsLocalizationKey: true, AllowAutomaticTranslation: true,
  });
}
b.write(FILE, { lint: true, strict: true });
// The practice run's overlay controls inside ManualExplorationUI lost the same STATIC rows; Result is rewritten by
// MiniGameTestUILogic and stays dynamic.
const MANUAL = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
const CONTROLS = { Title: "title", Back: "settings", Retry: "retry" };
const m = UIBuilder.read(MANUAL);
for (const [entity, key] of Object.entries(CONTROLS)) {
  m.patchComponent(`ScreenRoot/TestControls/${entity}`, "MOD.Core.TextGUIRendererComponent", {
    Text: `ui.minigame.test.${key}`, IsLocalizationKey: true, AllowAutomaticTranslation: true,
  });
}
m.write(MANUAL, { lint: true, strict: true });
console.log(JSON.stringify({ output: ["ui/MiniGameTestUI", "ui/ManualExplorationUI"],
  staticLabels: Object.keys(LABELS).length + Object.keys(CONTROLS).length }));
