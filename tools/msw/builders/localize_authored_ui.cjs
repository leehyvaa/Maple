#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { loadLocaleCatalog } = require("../lib/locale_catalog.cjs");
const { loadTextNodes, collectDynamicTextIds, isUserOwnedTextPath, INPUT_TYPES } = require("../lib/ui_localization_contract.cjs");
const { readCsv, serializeCsv, existingTextFormat, finalizeOutputs } = require("./dataset_generation_support.cjs");

function applyNativeLocalization(root, { write = false, onBindings = null, onUIOutputs = null } = {}) {
  const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const catalog = loadLocaleCatalog(dataDir, { rootDir: root, strict: true });
  const { builders, nodes } = loadTextNodes(root);
  const { dynamic } = collectDynamicTextIds(root, nodes);
  const bindingPath = path.join(dataDir, "LocalizedUIBindingData.csv");
  const table = readCsv(bindingPath);
  const bindings = new Map(table.rows.map(row => [`${row.uiPath}:${row.textField || "Text"}`, row]));
  const byKorean = new Map();
  for (const row of catalog.rows) if (!byKorean.has(row.ko)) byKorean.set(row.ko, row.Key);
  const changedFiles = new Set();
  const inputPaths = new Set([...nodes.values()].filter(n => INPUT_TYPES.includes(n.type)).map(n => n.path));
  let staticCount = 0, dynamicCount = 0;
  const failures = [];
  for (const node of nodes.values()) {
    const identity = `${node.path}:${node.field}`;
    let binding = bindings.get(identity);
    const original = node.component[node.field] || "";
    const inputValue = node.field === "Text" && inputPaths.has(node.path);
    const mutable = inputValue || (node.field === "Text" && dynamic.has(node.id)) || binding?.textMode === "DYNAMIC";
    let key = binding?.localeKey || (catalog.byKey.has(original) ? original : "");
    if (!key && byKorean.has(original) && /[가-힣A-Za-z]/.test(original)) key = byKorean.get(original);
    if (key && !catalog.byKey.has(key)) { failures.push(`Missing key ${key} at ${node.path}`); continue; }
    const updates = {};
    if (key) {
      if (!binding) { binding = { uiPath: node.path, localeKey: key }; bindings.set(identity, binding); }
      binding.textMode = mutable ? "DYNAMIC" : "STATIC";
      binding.textField = node.field;
      updates.IsLocalizationKey = !mutable;
      updates[node.field] = mutable ? catalog.byKey.get(key).ko : key;
      updates.AllowAutomaticTranslation = !inputValue && !(mutable && isUserOwnedTextPath(node.path));
      if (mutable) dynamicCount++; else staticCount++;
    } else {
      // Free text (names/codes/numbers) is never interpreted as a locale key.
      updates.IsLocalizationKey = false;
      updates.AllowAutomaticTranslation = !inputValue && (mutable || /[가-힣A-Za-z]/.test(original))
        && !isUserOwnedTextPath(node.path);
      if (!mutable && /[가-힣]/.test(original)) failures.push(`Uncatalogued static copy ${node.path}: ${original}`);
    }
    const builder = builders.get(node.file);
    if (Object.entries(updates).some(([key, value]) => node.component[key] !== value)) {
      builder.patchComponent(node.path, node.type, updates);
      changedFiles.add(node.file);
    }
  }
  // Native instructions replace the selectable custom locale dropdown.
  const headquarters = builders.get("HeadquartersUI.ui");
  const dropdown = headquarters.listEntities().find(n => n.path.endsWith("/LanguageDropdown"));
  if (dropdown) {
    if (headquarters.hasComponent(dropdown.path, "script.UIDropdown")) {
      headquarters.removeComponent(dropdown.path, "script.UIDropdown");
      changedFiles.add("HeadquartersUI.ui");
    }
    const button = dropdown.path + "/Btn";
    if (headquarters.hasComponent(button, "MOD.Core.TextGUIRendererComponent")) {
      const renderer = headquarters.getComponent(button, "MOD.Core.TextGUIRendererComponent");
      if (renderer.Text !== "ui.settings.platform_language" || renderer.IsLocalizationKey !== true || renderer.AllowAutomaticTranslation !== true) {
        headquarters.patchComponent(button, "MOD.Core.TextGUIRendererComponent", {
          Text: "ui.settings.platform_language", IsLocalizationKey: true, AllowAutomaticTranslation: true,
        });
        changedFiles.add("HeadquartersUI.ui");
      }
      if (headquarters.getComponent(button, "MOD.Core.ButtonComponent")?.Enable !== false) {
        headquarters.patchComponent(button, "MOD.Core.ButtonComponent", { Enable: false });
        changedFiles.add("HeadquartersUI.ui");
      }
      bindings.set(button + ":Text", { uiPath: button, localeKey: "ui.settings.platform_language", textMode: "STATIC", textField: "Text" });
      const icon = button + "/Img_Icon";
      if (headquarters.find(icon)?.jsonString?.enable !== false) {
        headquarters.patch(icon, { enable: false });
        changedFiles.add("HeadquartersUI.ui");
      }
    }
  }
  if (failures.length) throw new Error(failures.join("\n"));
  const rows = [...bindings.values()].filter(row => [...nodes.values()].some(n => n.path === row.uiPath && n.field === (row.textField || "Text")))
    .sort((a, b) => `${a.uiPath}:${a.textField}`.localeCompare(`${b.uiPath}:${b.textField}`, "en"));
  const output = serializeCsv(["uiPath", "localeKey", "textMode", "textField"], rows, existingTextFormat(bindingPath));
  if (onBindings) onBindings(output);
  if (write || onUIOutputs) {
    const stage = fs.mkdtempSync(path.join(os.tmpdir(), "msw-native-localization-"));
    try {
      const uiOutputs = new Map();
      for (const file of changedFiles) {
        const stagedFile = path.join(stage, file);
        builders.get(file).write(stagedFile);
        uiOutputs.set(`ui/${file}`, fs.readFileSync(stagedFile, "utf8"));
      }
      if (onUIOutputs) onUIOutputs(uiOutputs);
      if (write) {
        const outputs = new Map(uiOutputs);
        outputs.set("RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv", output);
        finalizeOutputs({liveDir:root, outputs, mode:{mode:"publish"}, label:"native-ui-localization"});
      }
    } finally {
      if (!path.resolve(stage).startsWith(path.resolve(os.tmpdir()) + path.sep + "msw-native-localization-")) throw new Error("Invalid localization stage");
      fs.rmSync(stage,{recursive:true,force:true});
    }
  }
  return { write, staticCount, dynamicCount, bindings: rows.length, changedFiles: [...changedFiles] };
}

if (require.main === module) {
  const log = console.log;
  console.log = () => {};
  let result;
  try {
    result = applyNativeLocalization(path.resolve(__dirname, "../../.."), { write: process.argv.includes("--write") });
  } finally { console.log = log; }
  console.log(JSON.stringify(result, null, 2));
}

module.exports = { applyNativeLocalization };
