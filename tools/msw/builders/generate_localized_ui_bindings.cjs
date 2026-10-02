"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { applyNativeLocalization } = require("./localize_authored_ui.cjs");
const { parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");

// Keep the generation entry point, including check/staging/publish. STATIC is
// an authoring index; only DYNAMIC rows initialize mutable runtime values.
const root = path.resolve(__dirname, "../../..");
const liveDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: root, liveDir });
let bindingsCsv;
let uiOutputs;
const savedLog = console.log;
console.log = () => {};
let plan;
try {
  plan = applyNativeLocalization(root, {
    write: false,
    onBindings: output => { bindingsCsv = output; },
    onUIOutputs: output => { uiOutputs = output; },
  });
} finally { console.log = savedLog; }
const manifestPath = path.join(liveDir, "DataSetManifestData.csv");
const manifest = fs.readFileSync(manifestPath, "utf8")
  .replace(/(LocalizedUIBindingData,SYSTEM,uiPath,)\d+/, "$1" + plan.bindings);
const outputs = new Map(uiOutputs);
outputs.set("RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv",bindingsCsv);
outputs.set("RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv",manifest);
const result = finalizeOutputs({ liveDir: root, mode, label: "localized-ui-bindings", outputs });
if (mode.mode === "check" && plan.changedFiles.length) throw new Error("Native UI settings need regeneration: " + plan.changedFiles.join(", "));
console.log(JSON.stringify({ ok: true, ...plan, write: mode.mode === "publish", ...result }));
